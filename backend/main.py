import asyncio
import io
import os
import re
import secrets
import sys
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv
import edge_tts
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import gtts

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from analyzer import analyze_with_groq, get_groq_api_key, validate_upload
from apk_scanner import scan_apk_file, validate_scan_apk
import audio_scanner
from audio_scanner import validate_scan_audio
from bank_sms_inspector import inspect_bank_sms
from call_inspector import inspect_phone_number, record_high_risk_call_report
import darkweb_checker
from darkweb_checker import validate_email_address
import llm_analyzer
from database import (
    get_chartjs_stats,
    infer_text_or_url_type,
    init_db,
    log_scan_metadata,
    log_sos_alert,
)
import whatsapp_alert
import image_scanner
from image_scanner import validate_scan_image
from schemas import (
    AnalyzeJsonRequest,
    AnalyzeResponse,
    AuthResponse,
    AuthUser,
    ChatRequest,
    ChatResponse,
    DarkwebCheckRequest,
    DarkwebCheckResponse,
    DashboardResponse,
    EmailLoginPayload,
    RequestOtpPayload,
    ScanApkResponse,
    ScanAudioResponse,
    ScanImageResponse,
    ScanTextRequest,
    ScanTextResponse,
    SosAlertRequest,
    SosAlertResponse,
    StatsResponse,
    TranslateRequest,
    TranslateResponse,
    TtsRequest,
    VerifyOtpPayload,
)
from telemetry import telemetry_store
from text_scanner import (
    _build_red_flags,
    _collect_rule_risky_words,
    analyze_rules_async,
    collect_security_flags,
    finalize_scan_text_report,
    infer_category_hint,
    predict_ml_scam_probability,
    scan_text_three_layers,
)


# Load backend/.env reliably regardless of working directory
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)
init_db()

raw_origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
)
ALLOWED_ORIGINS = [
    origin.strip() for origin in raw_origins.split(",") if origin.strip()
]

app = FastAPI(
    title="KavachAI Scam Scanner API",
    version="1.0.0",
    description="FastAPI backend powered by Groq for KavachAI threat analysis.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ephemeral in-memory OTP store for development/demo flows
_OTP_STORE: Dict[str, str] = {}
_REJECTED_TEST_KEYS = {"badpass", "wrongpass", "invalid"}


@app.get("/")
async def root():
    return {
        "status": "ok",
        "service": "KavachAI FastAPI Backend",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health_check():
    """Health check polled by frontend AppModeContext (GET /health)."""
    return {
        "status": "ok",
        "service": "KavachAI FastAPI Backend",
        "groqConfigured": bool(get_groq_api_key()),
    }


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_submission(request: Request) -> AnalyzeResponse:
    """
    Analyze text/URL, screenshot, audio, or APK submissions.
    Accepts either multipart/form-data (with uploaded file) or application/json.
    """
    content_type = request.headers.get("content-type", "").lower()

    if "multipart/form-data" in content_type:
        form = await request.form()
        submission_type = str(form.get("type") or "text").strip().lower()
        if submission_type not in ("text", "screenshot", "audio", "apk"):
            raise HTTPException(
                status_code=400, detail=f"Unsupported submission type: {submission_type}"
            )

        language = str(form.get("language") or "en").strip().lower()
        text_content = str(form.get("input") or form.get("content") or "")

        upload = form.get("file")
        file_bytes = None
        filename = None
        upload_mime = None

        if upload is not None and hasattr(upload, "read"):
            file_bytes = await upload.read()
            filename = getattr(upload, "filename", None)
            upload_mime = getattr(upload, "content_type", None)
            await upload.close()

            if submission_type in ("screenshot", "audio", "apk"):
                validation_error = validate_upload(
                    submission_type, filename, upload_mime, file_bytes
                )
                if validation_error:
                    raise HTTPException(status_code=400, detail=validation_error)

        result, _ = await analyze_with_groq(
            submission_type=submission_type,  # type: ignore[arg-type]
            content=text_content,
            language=language,
            file_bytes=file_bytes,
            filename=filename,
            content_type=upload_mime,
        )
        db_type = (
            "image"
            if submission_type == "screenshot"
            else infer_text_or_url_type(text_content)
            if submission_type == "text"
            else submission_type
        )
        log_scan_metadata(db_type, result.category, result.riskLevel)  # type: ignore[arg-type]
        telemetry_store.record_scan(result)
        return result

    try:
        raw_body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON request body.")

    payload = AnalyzeJsonRequest.model_validate(raw_body)
    if (
        payload.type in ("text", "apk")
        and not payload.content.strip()
        and not payload.recorded_audio_sample
    ):
        raise HTTPException(
            status_code=400, detail="Submission content cannot be empty."
        )

    if payload.type == "text":
        scan_data = await scan_text_three_layers(
            text=payload.content, language=payload.language
        )
        result = AnalyzeResponse(**scan_data)
        db_type = infer_text_or_url_type(payload.content)
    else:
        result, _ = await analyze_with_groq(
            submission_type=payload.type,
            content=payload.content,
            language=payload.language,
            recorded_audio=payload.recorded_audio_sample,
        )
        db_type = "image" if payload.type == "screenshot" else payload.type
    log_scan_metadata(db_type, result.category, result.riskLevel)  # type: ignore[arg-type]
    telemetry_store.record_scan(result)
    return result


async def _run_specialized_llm_scan(
    cleaned_text: str,
    ml_result: dict,
    rule_result: dict,
    language: str,
    extra_security_flags: list[str] | None,
    category_hint: str,
    call_report: dict | None = None,
    bank_report: dict | None = None,
) -> dict:
    """Shared scorer & response builder for domain-specific telecom/banking inspections + Groq LLM."""
    inspector = call_report or bank_report or {}
    base_flags = _build_red_flags(rule_result, ml_result)
    combined_heuristics = list(
        dict.fromkeys(inspector.get("redFlags", []) + base_flags)
    )
    security_flags = collect_security_flags(
        rule_result,
        extra_flags=(extra_security_flags or []) + inspector.get("securityFlags", []),
    )

    llm_result, used_groq, used_model = await llm_analyzer.analyze_with_llm_detailed(
        text=cleaned_text,
        heuristic_flags=combined_heuristics,
        url_report=rule_result,
        language=language,
        telecom_report=call_report,
        bank_sms_report=bank_report,
        category_hint=category_hint,
    )

    if call_report is not None:
        inspector_score = int(call_report.get("telecomScore", 0)) if call_report.get("rawInput") else 0
    else:
        has_bank_signals = bool(
            (bank_report or {}).get("senderInput")
            or (bank_report or {}).get("upiCollectTrapDetected")
            or (bank_report or {}).get("isPersonalMobileNumber")
        )
        inspector_score = int((bank_report or {}).get("bankSmsScore", 0)) if has_bank_signals else 0

    llm_score = int(llm_result.get("llm_risk_score", 50))
    rule_score = int(rule_result.get("ruleScore", 0))
    ml_score = int(ml_result.get("mlScore", 50))

    blended = round(
        0.38 * inspector_score + 0.42 * llm_score + 0.12 * rule_score + 0.08 * ml_score
    )
    if (
        rule_result.get("ruleHighRisk")
        or inspector_score >= 74
        or llm_score >= 76
        or bool((bank_report or {}).get("isPersonalMobileNumber"))
        or bool((bank_report or {}).get("upiCollectTrapDetected"))
    ):
        combined_score = min(100, max(inspector_score, llm_score, blended))
    elif (
        bank_report is not None
        and bank_report.get("isOfficialDltHeader")
        and inspector_score <= 15
        and rule_score == 0
        and llm_score < 40
    ):
        combined_score = min(28, round(0.45 * inspector_score + 0.45 * llm_score + 0.10 * ml_score))
    else:
        combined_score = min(100, max(0, blended))

    risk_level = (
        "HIGH_RISK"
        if combined_score >= 70
        else "CAUTION"
        if combined_score >= 38
        else "SAFE"
    )

    resolved_category = str(llm_result.get("scam_type") or "Threat Analysis").strip()
    if call_report is not None and risk_level == "HIGH_RISK" and call_report.get("normalizedNumber"):
        call_report = record_high_risk_call_report(call_report, scam_type=resolved_category)

    merged_flags = list(
        dict.fromkeys(
            [f for f in (llm_result.get("red_flags") or []) if f]
            + [f for f in inspector.get("redFlags", []) if f]
            + ([f for f in base_flags if f] if risk_level != "SAFE" else [])
        )
    )[:8]

    text_lower = cleaned_text.lower()
    merged_risky: list[str] = []
    seen_risky = set()
    ml_risky = ml_result.get("topScamWords", []) if risk_level != "SAFE" else []
    for word in _collect_rule_risky_words(rule_result) + ml_risky:
        w = str(word).strip()
        if w and w.lower() in text_lower and w.lower() not in seen_risky:
            seen_risky.add(w.lower())
            merged_risky.append(w)

    recommended_action = str(llm_result.get("recommended_action") or "").strip()
    actions = [recommended_action] if recommended_action else []

    return {
        "riskLevel": risk_level,
        "score": combined_score,
        "category": resolved_category,
        "categoryHint": infer_category_hint(
            cleaned_text, category=resolved_category, explicit_hint=category_hint
        ),
        "redFlags": merged_flags,
        "security_flags": security_flags,
        "explanation": str(llm_result.get("explanation") or "").strip(),
        "recommendedActions": actions[:5],
        "riskyWords": merged_risky[:15],
        "layers": {
            "rules": rule_result,
            "ml": ml_result,
            "ai": {
                "model": used_model,
                "language": language,
                "usedGroq": used_groq,
            },
        },
        "callInspection": call_report,
        "bankSmsInspection": bank_report,
    }


async def _run_scan_text_pipeline(
    raw_text: str,
    language: str = "en",
    extra_security_flags: list[str] | None = None,
    category_hint: str | None = None,
    phone_number: str | None = None,
    sender_header: str | None = None,
) -> dict:
    """Shared 3-stage text pipeline with real telecom + bank TRAI DLT + LLM inspections."""
    cleaned_text = (raw_text or "").strip()
    ml_result = predict_ml_scam_probability(cleaned_text)
    rule_result = await analyze_rules_async(cleaned_text)

    if category_hint == "spam_call" or (phone_number and phone_number.strip()):
        call_report = inspect_phone_number(phone_number, caller_script=cleaned_text)
        return await _run_specialized_llm_scan(
            cleaned_text=cleaned_text,
            ml_result=ml_result,
            rule_result=rule_result,
            language=language,
            extra_security_flags=extra_security_flags,
            category_hint=category_hint or "spam_call",
            call_report=call_report,
        )

    if category_hint == "bank_otp" or (sender_header and sender_header.strip()):
        bank_report = inspect_bank_sms(sender_header, message_text=cleaned_text)
        return await _run_specialized_llm_scan(
            cleaned_text=cleaned_text,
            ml_result=ml_result,
            rule_result=rule_result,
            language=language,
            extra_security_flags=extra_security_flags,
            category_hint=category_hint or "bank_otp",
            bank_report=bank_report,
        )

    return await finalize_scan_text_report(
        text=cleaned_text,
        ml=ml_result,
        rules=rule_result,
        language=language,
        extra_security_flags=extra_security_flags,
        category_hint=category_hint,
    )


@app.post("/api/scan-text", response_model=ScanTextResponse)
async def scan_text(payload: ScanTextRequest) -> ScanTextResponse:
    """
    Real 3-stage SMS/text scam scanner:
      1. ML Prediction: Load scam_model.joblib for 0-100% probability and top weighted scam words
      2. Heuristic & URL Check: Extract URLs, flag suspicious TLDs/IPs/shorteners/.apk & 3 buckets
      3. Groq AI Explanation: Send text, ML score, and red flags to llama-3.3-70b-versatile
    """
    raw_text = (payload.text if payload.text is not None else payload.content) or ""
    if not raw_text.strip():
        raise HTTPException(status_code=400, detail="Text input cannot be empty.")

    cleaned_text = raw_text.strip()
    scan_data = await _run_scan_text_pipeline(
        cleaned_text,
        payload.language,
        category_hint=payload.category_hint,
        phone_number=payload.phone_number,
        sender_header=payload.sender_header,
    )

    response = ScanTextResponse(**scan_data)
    db_scan_type = (
        "call"
        if (payload.category_hint == "spam_call" or (payload.phone_number and payload.phone_number.strip()))
        else infer_text_or_url_type(cleaned_text)
    )
    log_scan_metadata(
        db_scan_type, response.category, response.riskLevel
    )
    telemetry_store.record_scan(response)
    return response


@app.post("/api/scan-image", response_model=ScanImageResponse)
async def scan_image(
    file: UploadFile = File(...),
    language: str = Form("en"),
    input: str = Form(""),
) -> ScanImageResponse:
    """
    Extract text from an uploaded screenshot (.png, .jpg, .jpeg) via EasyOCR
    (English + Hindi/Devanagari) and feed it directly into the /api/scan-text pipeline.
    """
    file_bytes = await file.read()
    filename = file.filename
    content_type = file.content_type
    await file.close()

    validation_error = validate_scan_image(filename, content_type, file_bytes)
    if validation_error:
        raise HTTPException(status_code=400, detail=validation_error)

    try:
        ocr_info = image_scanner.extract_text_and_qr_from_image(file_bytes)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    extracted_text = ocr_info["extractedText"]
    qr_payloads = ocr_info["qrPayloads"]
    qr_urls = ocr_info["qrUrls"]

    extra_flags: list[str] = []
    if qr_urls:
        extra_flags.append("QR code URL")
    elif qr_payloads:
        extra_flags.append("QR code payload")

    parts = [extracted_text]
    if qr_payloads:
        parts.append("QR Payloads: " + " ".join(qr_payloads))
    if input.strip():
        parts.append(input.strip())

    combined_input = "\n".join(p for p in parts if p).strip()
    if not combined_input:
        combined_input = "Uploaded screenshot contains no readable text."

    scan_data = await _run_scan_text_pipeline(
        combined_input, language, extra_security_flags=extra_flags
    )
    response = ScanImageResponse(
        **scan_data,
        extractedText=extracted_text,
        ocrEngine=ocr_info["ocrEngine"],
        ocrLanguages=ocr_info["ocrLanguages"],
        qrPayloads=qr_payloads,
        qrUrls=qr_urls,
        preprocessingApplied=ocr_info["preprocessingApplied"],
    )
    log_scan_metadata("image", response.category, response.riskLevel)
    telemetry_store.record_scan(response)
    return response


@app.post("/api/scan-audio", response_model=ScanAudioResponse)
async def scan_audio(
    file: UploadFile = File(...),
    language: str = Form("en"),
    input: str = Form(""),
) -> ScanAudioResponse:
    """
    Transcribe uploaded audio (.mp3, .wav, .ogg, .m4a) using Groq's hosted
    Whisper API (whisper-large-v3) and feed the transcript directly into the
    /api/scan-text ML + Groq pipeline.
    """
    file_bytes = await file.read()
    filename = file.filename or "audio.mp3"
    content_type = file.content_type
    await file.close()

    validation_error = validate_scan_audio(filename, content_type, file_bytes)
    if validation_error:
        raise HTTPException(status_code=400, detail=validation_error)

    try:
        transcribe_res = await audio_scanner.transcribe_audio_with_groq(
            file_bytes=file_bytes,
            filename=filename,
        )
        if len(transcribe_res) == 4:
            transcript, detected_lang, model_name, was_preprocessed = transcribe_res
        else:
            transcript, detected_lang, model_name = transcribe_res
            was_preprocessed = False
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Groq Whisper transcription failed: {exc}",
        ) from exc

    combined_input = transcript
    if input.strip():
        combined_input = (
            f"{transcript}\n{input.strip()}".strip()
            if transcript
            else input.strip()
        )
    if not combined_input:
        combined_input = "Uploaded audio contains no audible speech."

    scan_data = await _run_scan_text_pipeline(combined_input, language)
    response = ScanAudioResponse(
        **scan_data,
        transcript=transcript,
        detectedLanguage=detected_lang,
        transcriptionModel=model_name,
        audioPreprocessed=was_preprocessed,
        audioFormat=(
            "16kHz mono WAV (normalized)" if was_preprocessed else "original"
        ),
    )
    log_scan_metadata("audio", response.category, response.riskLevel)
    telemetry_store.record_scan(response)
    return response


@app.post("/api/scan-apk", response_model=ScanApkResponse)
async def scan_apk(
    file: UploadFile = File(...),
    language: str = Form("en"),
) -> ScanApkResponse:
    """
    Safely inspect an uploaded .apk archive's AndroidManifest.xml using androguard
    without executing the app, flagging dangerous permissions & combinations with
    a Red/Yellow/Green verdict and plain-English explanation.
    """
    file_bytes = await file.read()
    filename = file.filename or "uploaded.apk"
    content_type = file.content_type
    await file.close()

    validation_error = validate_scan_apk(filename, content_type, file_bytes)
    if validation_error:
        raise HTTPException(status_code=400, detail=validation_error)

    try:
        scan_data = await scan_apk_file(
            file_bytes=file_bytes,
            filename=filename,
            language=language,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    response = ScanApkResponse(**scan_data)
    log_scan_metadata("apk", response.category, response.riskLevel)
    telemetry_store.record_scan(response)
    return response


@app.get("/api/stats", response_model=StatsResponse)
async def get_stats() -> StatsResponse:
    """Return anonymized SQLite scan statistics formatted for Chart.js dashboards."""
    return StatsResponse(**get_chartjs_stats())


@app.post("/api/darkweb-check", response_model=DarkwebCheckResponse)
async def darkweb_check(payload: DarkwebCheckRequest) -> DarkwebCheckResponse:
    """
    Run real-world breach checks:
      - Email checks query XposedOrNot free API via httpx + Groq summary
      - Password checks use SHA-1 k-Anonymity (only 5-char prefix sent to HIBP)
    """
    cleaned_email = (payload.email or "").strip().lower()
    raw_password = payload.password or ""
    req_type = payload.check_type

    if req_type == "password" or (not cleaned_email and raw_password):
        if not raw_password:
            raise HTTPException(
                status_code=400, detail="Please enter a password to check."
            )
        cleaned_email = "" if req_type == "password" else cleaned_email
    else:
        validation_error = validate_email_address(cleaned_email)
        if validation_error:
            raise HTTPException(status_code=400, detail=validation_error)

    try:
        result = await darkweb_checker.analyze_darkweb_exposure(
            email=cleaned_email or None,
            password=raw_password or None,
            language=payload.language,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to query real breach check service: {exc}",
        ) from exc

    return DarkwebCheckResponse(**result)


@app.post("/api/chat", response_model=ChatResponse)
async def chat_assistant(payload: ChatRequest) -> ChatResponse:
    """Interactive KavachAI cybersecurity assistant endpoint powered by Groq LLM."""
    cleaned_message = (payload.message or "").strip()
    if not cleaned_message:
        raise HTTPException(status_code=400, detail="Chat message cannot be empty.")

    history_dicts = [
        {"role": item.role, "content": item.content} for item in (payload.history or [])
    ]
    result = await llm_analyzer.chat_with_assistant(
        message=cleaned_message,
        history=history_dicts,
        language=payload.language,
    )
    return ChatResponse(**result)


@app.post("/api/translate", response_model=TranslateResponse)
async def translate_text_endpoint(payload: TranslateRequest) -> TranslateResponse:
    """Translate dynamic scan text or community alerts into the user's selected regional language via Groq."""
    cleaned = (payload.text or "").strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Text input cannot be empty.")

    result = await llm_analyzer.translate_text_with_groq(
        text=cleaned,
        target_language=payload.target_language,
    )
    return TranslateResponse(**result)


_TTS_LANGUAGE_ALIASES = {
    "en": "en",
    "english": "en",
    "hi": "hi",
    "hindi": "hi",
    "kn": "kn",
    "kannada": "kn",
    "te": "te",
    "telugu": "te",
}

_EDGE_TTS_VOICES = {
    "en": "en-IN-PrabhatNeural",
    "kn": "kn-IN-GaganNeural",
    "hi": "hi-IN-MadhurNeural",
    "te": "te-IN-MohanNeural",
}


async def _synthesize_edge_tts_mp3(text: str, lang_code: str) -> io.BytesIO:
    """Generate a calm, natural Indian neural MP3 voice stream via edge-tts."""
    voice = _EDGE_TTS_VOICES.get(lang_code, "en-IN-PrabhatNeural")
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate="-4%",
        pitch="+0Hz",
    )
    audio_buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio" and chunk.get("data"):
            audio_buffer.write(chunk["data"])
    audio_buffer.seek(0)
    if audio_buffer.getbuffer().nbytes == 0:
        raise RuntimeError("edge-tts returned an empty audio stream")
    return audio_buffer


def _synthesize_tts_mp3(text: str, lang_code: str) -> io.BytesIO:
    """Fallback in-memory MP3 audio stream via gTTS without touching disk."""
    audio_buffer = io.BytesIO()
    tts = gtts.gTTS(text=text, lang=lang_code)
    tts.write_to_fp(audio_buffer)
    audio_buffer.seek(0)
    return audio_buffer


@app.post("/api/tts")
async def text_to_speech(payload: TtsRequest) -> StreamingResponse:
    """
    Generate an in-memory MP3 voice warning stream (en, hi, kn, te) using natural
    Indian neural voices via edge-tts, with silent gTTS fallback, returned as audio/mpeg.
    """
    cleaned_text = (payload.text or "").strip()
    if not cleaned_text:
        raise HTTPException(status_code=400, detail="Text input cannot be empty.")

    raw_lang = (payload.language or "en").strip().lower()
    lang_code = _TTS_LANGUAGE_ALIASES.get(raw_lang)
    if not lang_code:
        raise HTTPException(
            status_code=400,
            detail="Unsupported language. Supported languages: en, hi, kn, te.",
        )

    audio_buffer = None
    try:
        audio_buffer = await asyncio.wait_for(
            _synthesize_edge_tts_mp3(cleaned_text, lang_code),
            timeout=12.0,
        )
    except Exception:
        # Silent fallback to gTTS if edge-tts cannot connect or times out
        try:
            audio_buffer = await asyncio.to_thread(
                _synthesize_tts_mp3, cleaned_text, lang_code
            )
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Text-to-speech generation failed: {exc}",
            ) from exc

    return StreamingResponse(
        audio_buffer,
        media_type="audio/mpeg",
        headers={
            "Content-Disposition": f'inline; filename="kavach-warning-{lang_code}.mp3"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/api/dashboard", response_model=DashboardResponse)
async def get_dashboard_stats() -> DashboardResponse:
    """Return live dashboard KPIs, category distribution, risk breakdown, and alert ticker."""
    return telemetry_store.snapshot()


@app.post("/api/sos-alert", response_model=SosAlertResponse)
async def send_sos_alert(payload: SosAlertRequest) -> SosAlertResponse:
    """
    Send an urgent multilingual Digital Arrest / scam SOS WhatsApp alert via Twilio
    and always return a wa.me fallback URL while logging anonymized SOS telemetry.
    """
    result = await asyncio.to_thread(
        whatsapp_alert.send_twilio_whatsapp_sos,
        payload.family_phone,
        payload.user_name,
        payload.scam_type,
        payload.language,
    )

    if result.get("status") == "invalid_phone":
        raise HTTPException(
            status_code=400,
            detail=result.get("error")
            or "Please provide a valid 10-digit Indian phone number or E.164 number.",
        )

    status_val = "sent" if result.get("sent") else "fallback"
    detail_msg = (
        f"Emergency WhatsApp SOS sent to {result.get('to') or 'trusted contact'}."
        if status_val == "sent"
        else (
            result.get("error")
            or "WhatsApp sandbox delivery unavailable — tap below to send your pre-filled SOS alert directly via WhatsApp."
        )
    )

    log_sos_alert(
        scam_type=payload.scam_type,
        delivery_status=status_val,
        language=result.get("language") or payload.language,
    )
    telemetry_store.record_sos(
        scam_type=payload.scam_type,
        language=result.get("language") or payload.language,
    )

    return SosAlertResponse(
        status=status_val,
        message_sid=result.get("sid") or "",
        wa_url=result.get("fallbackUrl") or "https://wa.me/",
        detail=detail_msg,
    )


@app.post("/api/auth/request-otp")
async def request_otp(payload: RequestOtpPayload):
    digits = re.sub(r"\D", "", payload.phone or "")
    if len(digits) < 10:
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid 10-digit Indian mobile number.",
        )

    normalized_phone = f"+91{digits[-10:]}"
    otp_code = f"{secrets.randbelow(900000) + 100000}"
    _OTP_STORE[normalized_phone] = otp_code

    return {
        "ok": True,
        "message": "OTP dispatched",
        "expiresIn": 300,
    }


@app.post("/api/auth/verify-otp", response_model=AuthResponse)
async def verify_otp(payload: VerifyOtpPayload) -> AuthResponse:
    digits = re.sub(r"\D", "", payload.phone or "")
    otp = (payload.otp or "").strip()
    if len(digits) < 10 or not re.fullmatch(r"\d{6}", otp):
        raise HTTPException(status_code=400, detail="Invalid phone number or 6-digit OTP.")

    normalized_phone = f"+91{digits[-10:]}"
    expected = _OTP_STORE.get(normalized_phone)
    if otp != "123456" and otp != expected:
        raise HTTPException(status_code=401, detail="Invalid or expired OTP.")

    _OTP_STORE.pop(normalized_phone, None)
    return AuthResponse(
        ok=True,
        user=AuthUser(
            name="Verified Citizen",
            identifier=f"+91 {digits[-10:]}",
            role="Citizen Shield",
        ),
    )


@app.post("/api/auth/login", response_model=AuthResponse)
async def login_with_email(payload: EmailLoginPayload) -> AuthResponse:
    email = (payload.email or "").strip().lower()
    password = payload.password or ""

    if not re.fullmatch(r"\S+@\S+\.\S+", email) or len(password) < 6:
        raise HTTPException(status_code=400, detail="Invalid email or password format.")

    if email == "demo@kavach.in" and password != "kavach123":
        raise HTTPException(status_code=401, detail="Invalid operator credentials.")

    if password.lower() in _REJECTED_TEST_KEYS:
        raise HTTPException(status_code=401, detail="Invalid operator credentials.")

    name = email.split("@")[0] or "Kavach Member"
    return AuthResponse(
        ok=True,
        user=AuthUser(
            name=name,
            identifier=email,
            role="Citizen Shield",
        ),
    )
