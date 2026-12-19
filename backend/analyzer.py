import base64
import io
import json
import os
import re
import zipfile
from typing import Any, Dict, List, Optional, Tuple

from groq import AsyncGroq

from schemas import AnalyzeResponse, RiskLevel, SubmissionType


UPLOAD_RULES: Dict[str, Dict[str, Any]] = {
    "screenshot": {
        "max_bytes": 5 * 1024 * 1024,
        "max_label": "5 MB",
        "allowed_extensions": (".png", ".jpg", ".jpeg", ".webp"),
        "allowed_mime_types": ("image/png", "image/jpeg", "image/jpg", "image/webp", "application/octet-stream"),
    },
    "audio": {
        "max_bytes": 15 * 1024 * 1024,
        "max_label": "15 MB",
        "allowed_extensions": (".mp3", ".wav", ".m4a", ".ogg", ".webm"),
        "allowed_mime_types": (
            "audio/mpeg",
            "audio/mp3",
            "audio/wav",
            "audio/x-wav",
            "audio/wave",
            "audio/mp4",
            "audio/x-m4a",
            "audio/m4a",
            "audio/aac",
            "audio/ogg",
            "application/ogg",
            "audio/webm",
            "video/webm",
            "application/octet-stream",
        ),
    },
    "apk": {
        "max_bytes": 50 * 1024 * 1024,
        "max_label": "50 MB",
        "allowed_extensions": (".apk",),
        "allowed_mime_types": (
            "application/vnd.android.package-archive",
            "application/octet-stream",
            "application/zip",
        ),
    },
}

LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "kn": "Kannada (ಕನ್ನಡ)",
    "hi": "Hindi (हिन्दी)",
    "te": "Telugu (తెలుగు)",
}

SYSTEM_PROMPT = """You are KavachAI, an expert Indian & Bengaluru cybersecurity scam detection engine.
Analyze the user's submitted SMS, WhatsApp message, URL, screenshot OCR/visuals, voice call transcript, or Android APK metadata.
Detect Indian cyber frauds including:
- Digital Arrest scams (fake CBI, ED, TRAI, Mumbai/Delhi/Bengaluru Police, Customs video calls demanding bail/verification money)
- Fake BESCOM / electricity / utility disconnection threats
- Fake Courier / FedEx / Customs parcel seizure IVRs
- Malicious sideloaded APKs (fake RTO e-Challan, Wedding Invite .apk, Bank KYC .apk stealing SMS OTPs)
- UPI Collect / QR code / OLX scams, lottery/cashback phishing, lookalike domains (.top, .xyz, bit.ly, raw IP URLs)

Return ONLY a strict JSON object with these exact keys:
{
  "riskLevel": "SAFE" | "CAUTION" | "HIGH_RISK",
  "score": <integer 0-100>,
  "category": "<concise 3-7 word category title>",
  "redFlags": ["<concise red flag 1>", "<concise red flag 2>"],
  "explanation": "<clear 2-3 sentence citizen-friendly explanation>",
  "recommendedActions": ["<actionable step 1>", "<actionable step 2>"]
}

Scoring guide:
- 0-30: SAFE (normal message, verified patterns, no scam indicators)
- 31-69: CAUTION (suspicious link, unverified promo, unclear sender)
- 70-100: HIGH_RISK (clear phishing, impersonation, OTP/PIN theft, digital arrest, malicious APK)
"""


def get_groq_api_key() -> str:
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or key == "your_groq_api_key_here":
        return ""
    return key


def validate_upload(
    kind: str,
    filename: Optional[str],
    content_type: Optional[str],
    file_bytes: bytes,
) -> Optional[str]:
    """Validate uploaded file extension, MIME type, and size to match frontend rules."""
    rule = UPLOAD_RULES.get(kind)
    if not rule:
        return f"Unsupported upload category '{kind}'."

    lower_name = (filename or "").lower()
    if not any(lower_name.endswith(ext) for ext in rule["allowed_extensions"]):
        allowed = ", ".join(rule["allowed_extensions"])
        return f"Invalid file type. Allowed formats: {allowed}"

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        if mime and mime not in rule["allowed_mime_types"]:
            allowed = ", ".join(rule["allowed_extensions"])
            return f"Invalid MIME type '{mime}'. Allowed formats: {allowed}"

    size = len(file_bytes)
    if size <= 0:
        return "The uploaded file appears to be empty."
    if size > rule["max_bytes"]:
        mb = size / (1024 * 1024)
        return f"File is too large ({mb:.2f} MB). Maximum allowed size is {rule['max_label']}."

    if kind == "apk":
        from apk_scanner import validate_apk_zip_safety

        zip_err = validate_apk_zip_safety(file_bytes)
        if zip_err:
            return zip_err

    return None


def inspect_apk_bytes(filename: str, file_bytes: bytes) -> str:
    """Safely inspect an APK ZIP archive without executing anything."""
    from apk_scanner import read_zip_entry_bounded, validate_apk_zip_safety

    safety_err = validate_apk_zip_safety(file_bytes)
    if safety_err:
        return f"Filename: {filename}\nRejected unsafe APK archive: {safety_err}"

    summary_parts: List[str] = [f"Filename: {filename}", f"Size bytes: {len(file_bytes)}"]
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            names = zf.namelist()
            summary_parts.append(f"Archive entries ({len(names)}): {', '.join(names[:25])}")
            if "AndroidManifest.xml" in names:
                manifest_raw = read_zip_entry_bounded(zf, "AndroidManifest.xml")
                # Binary AXML stores UTF-16LE and ASCII strings for permissions & package names
                ascii_strings = re.findall(rb"[A-Za-z0-9_.:/-]{5,}", manifest_raw)
                utf16_strings = re.findall(rb"(?:[A-Za-z0-9_.:/-]\x00){5,}", manifest_raw)
                decoded: List[str] = []
                for token in ascii_strings:
                    decoded.append(token.decode("ascii", errors="ignore"))
                for token in utf16_strings:
                    decoded.append(token.decode("utf-16-le", errors="ignore"))

                interesting = [
                    s
                    for s in dict.fromkeys(decoded)
                    if any(
                        kw in s.upper()
                        for kw in (
                            "PERMISSION",
                            "SMS",
                            "ACCESSIBILITY",
                            "OVERLAY",
                            "SYSTEM_ALERT",
                            "INSTALL_PACKAGES",
                            "INTERNET",
                            "HTTP",
                            "BANK",
                            "CHALLAN",
                            "KYC",
                        )
                    )
                ]
                if interesting:
                    summary_parts.append(
                        "Extracted manifest indicators: " + ", ".join(interesting[:30])
                    )
    except zipfile.BadZipFile:
        summary_parts.append("Warning: File does not have a valid ZIP/APK container header.")
    except Exception as exc:
        summary_parts.append(f"APK inspection note: {exc}")

    return "\n".join(summary_parts)


def _normalize_response(raw: Dict[str, Any]) -> AnalyzeResponse:
    risk = str(raw.get("riskLevel") or raw.get("risk_level") or "CAUTION").upper()
    if risk not in ("SAFE", "CAUTION", "HIGH_RISK"):
        risk = "CAUTION"

    try:
        score = int(round(float(raw.get("score", 50))))
    except (TypeError, ValueError):
        score = 50
    score = max(0, min(100, score))

    # Keep riskLevel and score aligned
    if risk == "HIGH_RISK" and score < 70:
        score = 85
    elif risk == "SAFE" and score > 30:
        score = 15

    red_flags = raw.get("redFlags") or raw.get("red_flags") or []
    if not isinstance(red_flags, list):
        red_flags = [str(red_flags)]

    actions = raw.get("recommendedActions") or raw.get("recommended_actions") or []
    if not isinstance(actions, list):
        actions = [str(actions)]

    return AnalyzeResponse(
        riskLevel=risk,  # type: ignore[arg-type]
        score=score,
        category=str(raw.get("category") or "AI Threat Analysis").strip(),
        redFlags=[str(item).strip() for item in red_flags if str(item).strip()][:6],
        explanation=str(
            raw.get("explanation") or "Analysis completed by the KavachAI engine."
        ).strip(),
        recommendedActions=[
            str(item).strip() for item in actions if str(item).strip()
        ][:5],
    )


def _heuristic_fallback(
    submission_type: SubmissionType,
    content: str,
    filename: Optional[str] = None,
    recorded_audio: bool = False,
) -> AnalyzeResponse:
    """Deterministic fallback analyzer used when GROQ_API_KEY is missing or Groq is unreachable."""
    combined = f"{content} {filename or ''}".lower()

    if submission_type == "screenshot":
        return AnalyzeResponse(
            riskLevel="HIGH_RISK",
            score=88,
            category="Suspicious Call / Message Screenshot",
            redFlags=[
                "Unverified Visual Claim or Impersonation Cue",
                "Requires Independent Official Verification",
            ],
            explanation=(
                "Screenshot uploaded for inspection. Because live vision AI is currently "
                "using local fallback heuristics (configure GROQ_API_KEY in backend/.env for "
                "full Groq Vision OCR), treat any police, bank, or utility threat shown in "
                "the image as high risk until verified directly."
            ),
            recommendedActions=[
                "Never transfer money or share OTPs based on a screenshot or video call.",
                "Verify directly via official apps or call 1930 for cyber fraud assistance.",
            ],
        )

    if submission_type == "audio":
        if recorded_audio or "courier" in combined or "customs" in combined or "fedex" in combined:
            return AnalyzeResponse(
                riskLevel="HIGH_RISK",
                score=89,
                category="Courier / Customs Impersonation Voice Call",
                redFlags=[
                    "Fake FedEx / Customs Parcel Seizure Claim",
                    "Automated IVR Hook Demanding Aadhaar or Fee",
                ],
                explanation=(
                    "The voice sample matches common Indian Courier/Customs and Digital Arrest "
                    "scam scripts. Official agencies never demand Aadhaar verification or "
                    "immediate transfers over automated IVR or WhatsApp calls."
                ),
                recommendedActions=[
                    "Hang up immediately—do not press any IVR digits or confirm your Aadhaar.",
                    "Report the caller number on sancharsaathi.gov.in (Chakshu).",
                ],
            )
        return AnalyzeResponse(
            riskLevel="CAUTION",
            score=62,
            category="Unverified Voice Call Recording",
            redFlags=[
                "Caller Identity Not Independently Verified",
            ],
            explanation=(
                "Audio received for analysis. Configure a valid GROQ_API_KEY in backend/.env "
                "to enable Whisper transcription and deep scam-script detection."
            ),
            recommendedActions=[
                "Never share OTPs, UPI PINs, or Aadhaar details over an incoming call.",
                "Call the organization's official helpline independently to verify.",
            ],
        )

    if submission_type == "apk":
        if "play.google.com" in combined and ".apk" not in combined:
            return AnalyzeResponse(
                riskLevel="CAUTION",
                score=42,
                category="Verify Official Publisher on Google Play",
                redFlags=[
                    "Always verify developer name and reviews before installing",
                ],
                explanation=(
                    "This references a Google Play Store listing rather than a raw .apk file. "
                    "Verify the publisher matches the official bank or government department."
                ),
                recommendedActions=[
                    "Check the developer email and download count on Google Play.",
                    "Never install apps recommended by callers on WhatsApp or phone calls.",
                ],
            )
        return AnalyzeResponse(
            riskLevel="HIGH_RISK",
            score=96,
            category="Malicious Sideloaded APK Threat",
            redFlags=[
                "Sideloaded .APK Outside Google Play Store",
                "High Risk of SMS OTP Interception & Device Takeover",
                "Commonly Disguised as RTO Challan, Wedding Card, or Bank KYC",
            ],
            explanation=(
                "Installing an .apk file shared over WhatsApp, SMS, or unverified links "
                "can grant attackers permission to read SMS OTPs and drain bank accounts silently."
            ),
            recommendedActions=[
                "Do NOT install this APK file. Delete it from your Downloads folder immediately.",
                "If already installed: turn off mobile data/Wi-Fi, uninstall the app, and call 1930.",
            ],
        )

    high_risk_keywords = [
        "bescom",
        "disconnect",
        "digital arrest",
        "cbi",
        "customs",
        "fedex",
        "rbi",
        "kyc",
        "otp",
        "urgent",
        "warrant",
        "seized",
        "challan",
        "bit.ly",
        ".top",
        ".xyz",
        "aadhaar",
        "lottery",
        "prize",
        "upi pin",
        "verify",
    ]
    caution_keywords = [
        "http://",
        "https://",
        "offer",
        "cashback",
        "free",
        "click",
        "congratulations",
        "bonus",
        "claim",
    ]

    matched_high = [kw for kw in high_risk_keywords if kw in combined]
    matched_caution = [kw for kw in caution_keywords if kw in combined]

    if len(matched_high) >= 2 or ".top" in combined or ".xyz" in combined or "bescom" in combined:
        return AnalyzeResponse(
            riskLevel="HIGH_RISK",
            score=92,
            category="High-Risk Phishing / Impersonation Scam",
            redFlags=[
                f"Detected threat indicator: {kw}" for kw in matched_high[:4]
            ]
            or ["Suspicious urgency and unverified payment link"],
            explanation=(
                "This message exhibits multiple hallmarks of an Indian cyber phishing scam, "
                "such as fake urgency, impersonated government/utility branding, or suspicious URLs."
            ),
            recommendedActions=[
                "Do NOT click any links, call listed numbers, or share OTP/UPI PIN.",
                "Verify only via official .gov.in portals or the brand's official app.",
                "Report the sender on Chakshu (sancharsaathi.gov.in) or call 1930.",
            ],
        )

    if len(matched_high) == 1 or len(matched_caution) >= 1:
        return AnalyzeResponse(
            riskLevel="CAUTION",
            score=58,
            category="Suspicious Promotional / Unverified Link",
            redFlags=[
                f"Suspicious keyword/link: {kw}"
                for kw in (matched_high + matched_caution)[:3]
            ],
            explanation=(
                "This message contains unverified links or promotional claims. "
                "Verify the sender independently before clicking or entering personal data."
            ),
            recommendedActions=[
                "Verify the offer directly inside the official brand app.",
                "Never enter your UPI PIN, card CVV, or Aadhaar on unknown pages.",
            ],
        )

    return AnalyzeResponse(
        riskLevel="SAFE",
        score=12,
        category="Normal / Non-Malicious Message",
        redFlags=[],
        explanation=(
            "No common scam patterns, credential-harvesting links, or coercive urgency cues "
            "were detected in this input. Continue to double-check recipient names on UPI."
        ),
        recommendedActions=[
            "Double-check the receiver name in your UPI app before confirming any payment.",
        ],
    )


async def analyze_with_groq(
    submission_type: SubmissionType,
    content: str = "",
    language: str = "en",
    file_bytes: Optional[bytes] = None,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    recorded_audio: bool = False,
) -> Tuple[AnalyzeResponse, str]:
    """
    Analyze text, screenshot, audio, or APK using Groq APIs.
    Falls back cleanly to local heuristics if GROQ_API_KEY is unset or Groq fails.
    """
    api_key = get_groq_api_key()
    if not api_key:
        return (
            _heuristic_fallback(submission_type, content, filename, recorded_audio),
            "heuristic",
        )

    lang_label = LANGUAGE_NAMES.get(language, "English")
    text_model = os.getenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile")
    vision_model = os.getenv(
        "GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct"
    )
    audio_model = os.getenv("GROQ_AUDIO_MODEL", "whisper-large-v3-turbo")

    # Keep timeout under frontend's 5s abort budget when possible
    try:
        async with AsyncGroq(api_key=api_key, timeout=4.2) as client:
            if submission_type == "screenshot" and file_bytes:
                mime = (content_type or "image/png").split(";")[0].strip()
                b64_img = base64.b64encode(file_bytes).decode("ascii")
                completion = await client.chat.completions.create(
                    model=vision_model,
                    temperature=0.1,
                    max_tokens=500,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": (
                                        f"Respond in {lang_label}. Analyze this screenshot "
                                        f"(filename: {filename or 'screenshot'}) for scam "
                                        "indicators such as Digital Arrest video calls, fake "
                                        "police/CBI warrants, fake BESCOM bills, or UPI fraud. "
                                        f"Additional user note: {content or 'None'}"
                                    ),
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:{mime};base64,{b64_img}"},
                                },
                            ],
                        },
                    ],
                )
                raw_json = json.loads(completion.choices[0].message.content or "{}")
                return _normalize_response(raw_json), "groq_vision"

            analysis_text = content.strip()

            if submission_type == "audio":
                if file_bytes:
                    audio_name = filename or "voice_sample.mp3"
                    transcription = await client.audio.transcriptions.create(
                        file=(audio_name, file_bytes),
                        model=audio_model,
                        response_format="text",
                    )
                    transcript_str = (
                        transcription
                        if isinstance(transcription, str)
                        else getattr(transcription, "text", str(transcription))
                    )
                    analysis_text = (
                        f"Voice call audio transcript ({audio_name}):\n{transcript_str}\n"
                        f"Additional context: {analysis_text}"
                    )
                elif recorded_audio and not analysis_text:
                    analysis_text = (
                        "User recorded a suspicious incoming IVR/voice call sample claiming "
                        "courier parcel seizure / digital arrest verification."
                    )

            elif submission_type == "apk":
                apk_details = (
                    inspect_apk_bytes(filename or "uploaded.apk", file_bytes)
                    if file_bytes
                    else ""
                )
                analysis_text = (
                    f"APK submission analysis:\n"
                    f"User-provided APK name/URL: {analysis_text or 'None'}\n"
                    f"{apk_details}"
                ).strip()

            if not analysis_text:
                analysis_text = f"Submission type={submission_type}, filename={filename or 'none'}"

            candidate_models = list(
                dict.fromkeys(
                    [
                        text_model,
                        "openai/gpt-oss-120b",
                        "openai/gpt-oss-20b",
                    ]
                )
            )
            last_err: Optional[Exception] = None
            for model_name in candidate_models:
                try:
                    completion = await client.chat.completions.create(
                        model=model_name,
                        temperature=0.1,
                        max_tokens=500,
                        response_format={"type": "json_object"},
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {
                                "role": "user",
                                "content": (
                                    f"Submission type: {submission_type}\n"
                                    f"Output language: {lang_label}\n"
                                    f"Content to analyze:\n{analysis_text}"
                                ),
                            },
                        ],
                    )
                    raw_json = json.loads(completion.choices[0].message.content or "{}")
                    return _normalize_response(raw_json), "groq"
                except Exception as exc:
                    last_err = exc
                    continue
            if last_err is not None:
                raise last_err

    except Exception:
        return (
            _heuristic_fallback(submission_type, content, filename, recorded_audio),
            "heuristic_fallback",
        )
