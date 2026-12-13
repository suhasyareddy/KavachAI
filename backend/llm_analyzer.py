import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from groq import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AsyncGroq,
    BadRequestError,
    NotFoundError,
    RateLimitError,
)
from pydantic import BaseModel, Field, field_validator

from text_scanner import (
    _fallback_explanation,
    _score_buckets_and_urls,
    predict_ml_scam_probability,
)
from url_inspector import _analyze_url_flags

ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

PRIMARY_GROQ_MODEL = "llama-3.3-70b-versatile"

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "en": "English",
    "kn": "Kannada script (ಕನ್ನಡ)",
    "hi": "Devanagari Hindi (हिन्दी)",
    "te": "Telugu script (తెలుగు)",
}


class LLMAnalysisResult(BaseModel):
    """Strict schema matching the 5 exact keys required from analyze_with_llm."""

    scam_type: str = Field(min_length=1)
    llm_risk_score: int = Field(ge=0, le=100)
    explanation: str = Field(min_length=1)
    red_flags: List[str] = Field(default_factory=list, max_length=4)
    recommended_action: str = Field(min_length=1)

    @field_validator("llm_risk_score", mode="before")
    @classmethod
    def _coerce_score(cls, value: Any) -> int:
        try:
            num = int(round(float(value)))
        except (TypeError, ValueError):
            num = 50
        return max(0, min(100, num))

    @field_validator("red_flags", mode="before")
    @classmethod
    def _normalize_red_flags(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            items = [part.strip() for part in value.split(";") if part.strip()]
        elif isinstance(value, list):
            items = [str(item).strip() for item in value if str(item).strip()]
        else:
            items = []
        return items[:4]


def _normalize_language(language: str) -> str:
    code = (language or "en").strip().lower()
    return code if code in SUPPORTED_LANGUAGES else "en"


def _extract_url_inspections(url_report: Any) -> List[Dict[str, Any]]:
    """Normalize diverse url_report shapes into a list of URL inspection dicts."""
    if not isinstance(url_report, dict) or not url_report:
        return []
    if isinstance(url_report.get("urlInspections"), list):
        return [item for item in url_report["urlInspections"] if isinstance(item, dict)]
    if "originalUrl" in url_report or "finalUrl" in url_report:
        return [url_report]

    inspections: List[Dict[str, Any]] = []
    for raw_url in url_report.get("urls") or url_report.get("extractedUrls") or []:
        if isinstance(raw_url, str) and raw_url.strip():
            u = raw_url.strip()
            inspections.append(
                _analyze_url_flags(
                    u,
                    u,
                    [u],
                    {},
                    {"status": "unchecked", "malicious": False, "tags": []},
                )
            )
    return inspections


def _infer_english_scam_type(
    text: str,
    heuristic_flags: List[Any],
    inspections: List[Dict[str, Any]],
    risk_level: str,
    telecom_report: Optional[Dict[str, Any]] = None,
    bank_sms_report: Optional[Dict[str, Any]] = None,
) -> str:
    combined = " ".join(
        [
            text or "",
            " ".join(str(f) for f in (heuristic_flags or [])),
            " ".join(
                f"{item.get('finalUrl', '')} {' '.join(item.get('redFlags', []))}"
                for item in inspections
            ),
        ]
    ).lower()

    if isinstance(bank_sms_report, dict) and (bank_sms_report.get("senderInput") or bank_sms_report.get("upiCollectTrapDetected")):
        if bank_sms_report.get("isPersonalMobileNumber") or bank_sms_report.get("upiCollectTrapDetected"):
            return "Fake Bank Alert / UPI OTP Trap"
        if bank_sms_report.get("isOfficialDltHeader") and risk_level == "SAFE":
            return f"Genuine Bank Alert ({bank_sms_report.get('matchedBankName') or bank_sms_report.get('matchedHeader')})"

    if isinstance(telecom_report, dict) and telecom_report.get("rawInput"):
        if telecom_report.get("spoofedInternational"):
            return "Spoofed International Agency Call"
        if not telecom_report.get("isValid") and not telecom_report.get("traiPrefix"):
            return "Invalid / Fake Caller ID Scam"
        if telecom_report.get("traiPrefix") in ("140", "160") and risk_level != "SAFE":
            return f"TRAI {telecom_report['traiPrefix']} Telemarketer / Fraud Call"

    if ".apk" in combined:
        return "Malicious APK Lure"
    if any(k in combined for k in ("digital arrest", "cbi", "warrant", "narcotics", "customs", "police")):
        return "Digital Arrest Scam"
    if any(k in combined for k in ("bescom", "electricity", "power disconnect", "bill")):
        return "Fake Electricity Bill Phishing"
    if any(k in combined for k in ("kyc", "pan", "aadhaar", "sbi", "hdfc", "icici", "upi")):
        return "Bank / KYC Phishing"
    if risk_level == "HIGH_RISK":
        return "High-Risk Cyber Scam"
    if risk_level == "CAUTION":
        return "Suspicious Phishing Attempt"
    return "Safe Communication"


def _build_local_fallback(
    text: str,
    heuristic_flags: List[Any],
    url_report: Dict[str, Any],
    language: str,
    telecom_report: Optional[Dict[str, Any]] = None,
    bank_sms_report: Optional[Dict[str, Any]] = None,
    category_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Combine local ML classifier + rule/URL/telecom/bank-DLT heuristics when Groq API is unavailable."""
    lang = _normalize_language(language)
    cleaned_text = (text or "").strip()

    ml = predict_ml_scam_probability(cleaned_text)
    inspections = _extract_url_inspections(url_report)
    rules = _score_buckets_and_urls(cleaned_text, inspections)

    ml_score = int(ml.get("mlScore", 50))
    rule_score = int(rules.get("ruleScore", 0))
    telecom_score = (
        int(telecom_report.get("telecomScore", 0))
        if isinstance(telecom_report, dict) and telecom_report.get("rawInput")
        else 0
    )
    bank_score = (
        int(bank_sms_report.get("bankSmsScore", 0))
        if isinstance(bank_sms_report, dict)
        and (
            bank_sms_report.get("senderInput")
            or bank_sms_report.get("upiCollectTrapDetected")
            or bank_sms_report.get("isPersonalMobileNumber")
        )
        else 0
    )
    has_heuristics = bool(heuristic_flags)
    if (
        has_heuristics
        and rules.get("bucketCount", 0) == 0
        and rule_score < 45
        and not telecom_score
        and not bank_score
    ):
        rule_score = min(100, rule_score + 20 * len(heuristic_flags))

    dominant_inspector_score = max(telecom_score, bank_score)
    if dominant_inspector_score >= 70:
        combined_score = max(
            dominant_inspector_score,
            round(0.55 * dominant_inspector_score + 0.25 * rule_score + 0.20 * ml_score),
        )
        risk_level = "HIGH_RISK"
    elif rules.get("ruleHighRisk") or len(heuristic_flags or []) >= 2:
        combined_score = max(78, round(0.6 * rule_score + 0.4 * ml_score))
        risk_level = "HIGH_RISK"
    elif rules.get("suspiciousUrls") and (ml_score >= 55 or rules.get("bucketCount", 0) >= 1):
        combined_score = max(74, round(0.55 * rule_score + 0.45 * ml_score))
        risk_level = "HIGH_RISK"
    elif (
        isinstance(bank_sms_report, dict)
        and bank_sms_report.get("isOfficialDltHeader")
        and bank_score <= 15
        and rule_score == 0
        and not rules.get("suspiciousUrls")
    ):
        combined_score = min(22, round(0.65 * bank_score + 0.35 * ml_score))
        risk_level = "SAFE"
    else:
        if dominant_inspector_score > 0:
            combined_score = round(
                0.5 * dominant_inspector_score + 0.3 * rule_score + 0.2 * ml_score
            )
        elif rules.get("bucketCount", 0) == 0 and not rules.get("suspiciousUrls") and not has_heuristics:
            combined_score = ml_score
        else:
            combined_score = round(0.55 * rule_score + 0.45 * ml_score)
        combined_score = max(0, min(100, combined_score))
        risk_level = (
            "HIGH_RISK" if combined_score >= 70 else "CAUTION" if combined_score >= 38 else "SAFE"
        )

    fallback_copy = _fallback_explanation(risk_level, rules, lang, category_hint=category_hint)
    scam_type = _infer_english_scam_type(
        cleaned_text,
        heuristic_flags,
        inspections,
        risk_level,
        telecom_report=telecom_report,
        bank_sms_report=bank_sms_report,
    )

    flags: List[str] = [str(f).strip() for f in (heuristic_flags or []) if str(f).strip()]
    for report in (telecom_report, bank_sms_report):
        if isinstance(report, dict):
            for rf in report.get("redFlags") or []:
                if rf not in flags:
                    flags.append(rf)
    for insp in inspections:
        for rf in insp.get("redFlags") or []:
            if rf not in flags:
                flags.append(rf)
    for rf in fallback_copy.get("redFlags") or []:
        if rf not in flags:
            flags.append(rf)
    if not flags and risk_level != "SAFE" and ml.get("topScamWords"):
        flags.append(f"Suspicious keywords: {', '.join(ml['topScamWords'][:3])}")

    actions = fallback_copy.get("actions") or []
    recommended_action = str(actions[0]).strip() if actions else (
        "Do not click unverified links or share OTPs, and call 1930 if targeted."
    )

    validated = LLMAnalysisResult(
        scam_type=scam_type,
        llm_risk_score=combined_score,
        explanation=str(fallback_copy.get("explanation") or "").strip(),
        red_flags=flags[:4],
        recommended_action=recommended_action,
    )
    return validated.model_dump()


def _create_async_groq_client(api_key: str) -> AsyncGroq:
    """Initialize AsyncGroq client using GROQ_API_KEY from environment."""
    return AsyncGroq(api_key=api_key, timeout=18.0)


async def analyze_with_llm_detailed(
    text: str,
    heuristic_flags: list,
    url_report: dict,
    language: str = "en",
    telecom_report: Optional[Dict[str, Any]] = None,
    bank_sms_report: Optional[Dict[str, Any]] = None,
    category_hint: Optional[str] = None,
) -> Tuple[Dict[str, Any], bool, str]:
    """
    Analyze a suspicious message/URL/phone call/bank SMS via Groq LLM (llama-3.3-70b-versatile),
    returning (validated_result_dict, used_groq, model_name).
    """
    lang = _normalize_language(language)
    lang_description = SUPPORTED_LANGUAGES[lang]
    cleaned_text = (text or "").strip()

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here" or not cleaned_text:
        return (
            _build_local_fallback(
                cleaned_text,
                heuristic_flags,
                url_report,
                lang,
                telecom_report=telecom_report,
                bank_sms_report=bank_sms_report,
                category_hint=category_hint,
            ),
            False,
            PRIMARY_GROQ_MODEL,
        )

    configured_fallback = os.getenv("GROQ_TEXT_MODEL", "").strip()
    candidate_models = list(
        dict.fromkeys(
            m
            for m in (
                PRIMARY_GROQ_MODEL,
                configured_fallback,
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
            )
            if m
        )
    )

    system_prompt = (
        "You are an Indian cybersecurity analyst protecting everyday citizens from "
        "Digital Arrest scams (fake CBI/ED/police/TRAI video calls), fake banking/OTP/UPI collect traps, "
        "vishing/spam caller spoofing, and malicious .apk files. Be calm, clear, and practical. Return ONLY valid JSON."
    )

    telecom_block = (
        f"Telecom & phonenumbers inspection metadata (from Google phonenumbers + SQLite community reports): "
        f"{json.dumps(telecom_report, ensure_ascii=False)}\n"
        if isinstance(telecom_report, dict) and telecom_report
        else ""
    )
    bank_sms_block = (
        f"Indian Banking SMS & TRAI DLT Header Analysis: {json.dumps(bank_sms_report, ensure_ascii=False)}\n"
        "Note: Genuine Indian bank SMS/OTPs MUST come from official 6-character TRAI DLT headers (XX-XXXXXX like HDFCBK, SBIINB, ICICIB, AXISBK, CANBNK, KOTAKB, PNBSMS) and NEVER from regular 10-digit mobile numbers or contain UPI collect-request/'Enter UPI PIN to receive money' traps. Explain clearly whether the alert is genuine or a fake OTP trap.\n"
        if isinstance(bank_sms_report, dict) and bank_sms_report
        else ""
    )
    hint_block = f"Requested scan category focus: {category_hint}\n" if category_hint else ""

    user_prompt = (
        f"Requested language code: '{lang}' ({lang_description})\n"
        f"{hint_block}"
        f"Heuristic flags detected: {json.dumps(heuristic_flags or [], ensure_ascii=False)}\n"
        f"URL inspection report: {json.dumps(url_report or {}, ensure_ascii=False)}\n"
        f"{telecom_block}"
        f"{bank_sms_block}\n"
        f"User-submitted content:\n{cleaned_text}\n\n"
        "Return valid JSON with these EXACT keys:\n"
        "{\n"
        '  "scam_type": "<short label in English, e.g. Digital Arrest Scam, Genuine Bank OTP Alert, Fake Bank Alert / UPI OTP Trap, Safe Communication>",\n'
        '  "llm_risk_score": <integer from 0 to 100>,\n'
        f'  "explanation": "<EXACTLY 2 calm, simple sentences written natively in {lang_description} factoring sender header/telecom/DLT findings and message content>",\n'
        f'  "red_flags": ["<short warning sign 1 in {lang_description}>", "<up to 4 short warning signs; empty list if genuinely SAFE>"],\n'
        f'  "recommended_action": "<EXACTLY 1 clear sentence telling the user what to do next in {lang_description}>"\n'
        "}\n"
        "Keep red_flags to at most 4 short strings."
    )

    try:
        async with _create_async_groq_client(api_key) as client:
            for model_name in candidate_models:
                try:
                    completion = await client.chat.completions.create(
                        model=model_name,
                        temperature=0.1,
                        max_tokens=1800,
                        response_format={"type": "json_object"},
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    )
                    raw_content = (completion.choices[0].message.content or "").strip()
                    if not raw_content:
                        continue
                    parsed = json.loads(raw_content)
                    validated = LLMAnalysisResult.model_validate(parsed)
                    return validated.model_dump(), True, model_name
                except (NotFoundError, BadRequestError):
                    continue
                except (APITimeoutError, RateLimitError, APIConnectionError):
                    return (
                        _build_local_fallback(
                            cleaned_text,
                            heuristic_flags,
                            url_report,
                            lang,
                            telecom_report=telecom_report,
                            bank_sms_report=bank_sms_report,
                            category_hint=category_hint,
                        ),
                        False,
                        model_name,
                    )
                except (APIError, json.JSONDecodeError, ValueError):
                    continue
    except Exception:
        return (
            _build_local_fallback(
                cleaned_text,
                heuristic_flags,
                url_report,
                lang,
                telecom_report=telecom_report,
                bank_sms_report=bank_sms_report,
                category_hint=category_hint,
            ),
            False,
            PRIMARY_GROQ_MODEL,
        )

    return (
        _build_local_fallback(
            cleaned_text,
            heuristic_flags,
            url_report,
            lang,
            telecom_report=telecom_report,
            bank_sms_report=bank_sms_report,
            category_hint=category_hint,
        ),
        False,
        PRIMARY_GROQ_MODEL,
    )


async def analyze_with_llm(
    text: str,
    heuristic_flags: list,
    url_report: dict,
    language: str = "en",
    telecom_report: Optional[Dict[str, Any]] = None,
    bank_sms_report: Optional[Dict[str, Any]] = None,
    category_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Analyze a suspicious message/URL/call/bank SMS via Groq LLM (llama-3.3-70b-versatile) returning
    strict JSON with scam_type, llm_risk_score, explanation, red_flags, and recommended_action.
    Falls back cleanly to local ML + rule/telecom/bank-DLT explanation on timeout or rate-limit errors.
    """
    result, _, _ = await analyze_with_llm_detailed(
        text=text,
        heuristic_flags=heuristic_flags,
        url_report=url_report,
        language=language,
        telecom_report=telecom_report,
        bank_sms_report=bank_sms_report,
        category_hint=category_hint,
    )
    return result


_CHAT_FALLBACKS: Dict[str, Dict[str, str]] = {
    "en": {
        "digital_arrest": "This sounds like a Digital Arrest scam. Real Police, CBI, ED, or RBI never interrogate people on video calls or ask for money; hang up immediately and call 1930.",
        "apk": "Never install .apk files shared on WhatsApp or SMS, even if named RTO Challan or Bank KYC. If already installed, turn off Wi-Fi/mobile data, uninstall it, and call 1930 immediately.",
        "upi": "Never enter your UPI PIN to receive money or verify an electricity bill. If you lost money, call the National Cyber Helpline 1930 immediately and report at cybercrime.gov.in.",
        "default": "Stay cautious: never share OTPs, UPI PINs, or click unverified links, and verify electricity or bank notices only in official apps. For fraud help, call 1930.",
    },
    "kn": {
        "digital_arrest": "ಇದು ನಕಲಿ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆಯಾಗಿದೆ. ನಿಜವಾದ ಪೊಲೀಸ್, CBI ಅಥವಾ RBI ಎಂದಿಗೂ ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ಹಣ ಕೇಳುವುದಿಲ್ಲ; ತಕ್ಷಣ ಕರೆ ಕಡಿತಗೊಳಿಸಿ 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
        "apk": "WhatsApp ಅಥವಾ SMS ನಲ್ಲಿ ಬರುವ .apk ಫೈಲ್‌ಗಳನ್ನು ಎಂದಿಗೂ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಡಿ. ಈಗಾಗಲೇ ಇನ್‌ಸ್ಟಾಲ್ ಆಗಿದ್ದರೆ Wi-Fi/ಡೇಟಾ ಆಫ್ ಮಾಡಿ, ಆ್ಯಪ್ ತೆಗೆದುಹಾಕಿ ಮತ್ತು 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
        "upi": "ಹಣ ಪಡೆಯಲು ಅಥವಾ ಬಿಲ್ ಪರಿಶೀಲಿಸಲು ಎಂದಿಗೂ UPI PIN ನಮೂದಿಸಬೇಡಿ. ಹಣ ಕಳೆದುಕೊಂಡರೆ ತಕ್ಷಣ 1930 ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ ಮತ್ತು cybercrime.gov.in ನಲ್ಲಿ ದೂರು ನೀಡಿ.",
        "default": "ಎಚ್ಚರಿಕೆಯಿಂದಿರಿ: OTP, UPI PIN ಅಥವಾ ಬ್ಯಾಂಕ್ ವಿವರಗಳನ್ನು ಯಾರಿಗೂ ನೀಡಬೇಡಿ ಮತ್ತು ಅಪರಿಚಿತ ಲಿಂಕ್ ಕ್ಲಿಕ್ ಮಾಡಬೇಡಿ. ವಂಚನೆ ಸಹಾಯಕ್ಕಾಗಿ 1930 ಗೆ ಕರೆ ಮಾಡಿ.",
    },
    "hi": {
        "digital_arrest": "यह डिजिटल अरेस्ट घोटाला लगता है। असली पुलिस, CBI, ED या RBI कभी वीडियो कॉल पर पूछताछ नहीं करते और न ही पैसे मांगते हैं; तुरंत कॉल काटें और 1930 पर कॉल करें।",
        "apk": "WhatsApp या SMS पर भेजी गई कोई भी .apk फाइल कभी इंस्टॉल न करें। यदि इंस्टॉल हो गई है तो तुरंत Wi-Fi/मोबाइल डेटा बंद करें, ऐप हटाएं और 1930 पर कॉल करें।",
        "upi": "पैसे प्राप्त करने या बिल अपडेट करने के लिए कभी भी UPI PIN न डालें। यदि पैसे कट गए हैं तो तुरंत राष्ट्रीय साइबर हेल्पलाइन 1930 पर कॉल करें और cybercrime.gov.in पर रिपोर्ट करें।",
        "default": "सावधान रहें: कभी भी OTP, UPI PIN या बैंक जानकारी साझा न करें और अनजान लिंक पर क्लिक न करें। किसी भी साइबर ठगी की मदद के लिए 1930 पर कॉल करें।",
    },
    "te": {
        "digital_arrest": "ఇది నకిలీ డిజిటల్ అరెస్ట్ మోసంలా ఉంది. నిజమైన పోలీసు, CBI లేదా RBI ఎప్పుడూ వీడియో కాల్‌లో డబ్బు అడగరు; వెంటనే కాల్ కట్ చేసి 1930 కు కాల్ చేయండి.",
        "apk": "WhatsApp లేదా SMS లో వచ్చే .apk ఫైళ్లను ఎప్పుడూ ఇన్‌స్టాల్ చేయవద్దు. ఇప్పటికే ఇన్‌స్టాల్ చేసి ఉంటే Wi-Fi/డేటా ఆఫ్ చేసి, యాప్ అన్‌ఇన్‌స్టాల్ చేసి 1930 కు కాల్ చేయండి.",
        "upi": "డబ్బు అందుకోవడానికి లేదా బిల్ అప్‌డేట్ చేయడానికి ఎప్పుడూ UPI PIN నమోదు చేయవద్దు. డబ్బు పోయినట్లయితే వెంటనే 1930 కు కాల్ చేసి cybercrime.gov.in లో ఫిర్యాదు చేయండి.",
        "default": "జాగ్రత్తగా ఉండండి: OTP, UPI PIN లేదా బ్యాంక్ వివరాలు పంచుకోవద్దు మరియు తెలియని లింక్‌లను క్లిక్ చేయవద్దు. సైబర్ మోసం సహాయం కోసం 1930 కు కాల్ చేయండి.",
    },
}


def _build_chat_fallback(message: str, language: str, risk_level: str) -> str:
    lang = _normalize_language(language)
    bank = _CHAT_FALLBACKS.get(lang, _CHAT_FALLBACKS["en"])
    lower = (message or "").lower()
    if any(k in lower for k in ("digital arrest", "cbi", "police", "warrant", "skype", "video call", "customs")):
        return bank["digital_arrest"]
    if ".apk" in lower or "app" in lower or "challan" in lower:
        return bank["apk"]
    if any(k in lower for k in ("upi", "money", "lost", "scammed", "fraud", "debited", "bank", "bescom", "bill", "kyc", "1930")):
        return bank["upi"]
    if risk_level == "HIGH_RISK":
        return bank["upi"]
    return bank["default"]


async def chat_with_assistant(
    message: str,
    history: List[Dict[str, str]] | None = None,
    language: str = "en",
) -> Dict[str, Any]:
    """
    Multi-turn KavachAI cybersecurity chatbot powered by Groq (with local fallback).
    Responds calmly and concisely in the user's selected language (en, kn, hi, te).
    """
    lang = _normalize_language(language)
    lang_description = SUPPORTED_LANGUAGES[lang]
    cleaned = (message or "").strip()

    # Quick local signal check in case the user pasted a scam message or URL directly into chat
    ml_check = predict_ml_scam_probability(cleaned)
    ml_score = int(ml_check.get("mlScore", 0))
    lower_msg = cleaned.lower()
    has_scam_cues = any(
        k in lower_msg
        for k in (
            "http://",
            "https://",
            ".apk",
            "digital arrest",
            "bescom",
            "warrant",
            "cbi",
            "otp",
            "upi pin",
        )
    )
    detected_risk: str | None = None
    if ml_score >= 70 or (has_scam_cues and ml_score >= 50):
        detected_risk = "HIGH_RISK"
    elif has_scam_cues or ml_score >= 42:
        detected_risk = "CAUTION"

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here" or not cleaned:
        return {
            "reply": _build_chat_fallback(cleaned, lang, detected_risk or "SAFE"),
            "language": lang,
            "usedGroq": False,
            "aiModel": PRIMARY_GROQ_MODEL,
            "detectedRiskLevel": detected_risk,
        }

    configured_fallback = os.getenv("GROQ_TEXT_MODEL", "").strip()
    candidate_models = list(
        dict.fromkeys(
            m
            for m in (
                PRIMARY_GROQ_MODEL,
                configured_fallback,
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
            )
            if m
        )
    )

    system_prompt = (
        "You are KavachAI Assistant, a calm, trustworthy Indian cybersecurity helper protecting everyday citizens "
        "(including seniors) from Digital Arrest scams, fake BESCOM/electricity bills, KYC phishing, malicious .apk apps, "
        "UPI fraud, and dark-web password leaks. Give clear, concise answers in 2 to 4 short sentences with practical steps "
        "(such as hanging up, never sharing OTP/UPI PIN, calling helpline 1930, or reporting at cybercrime.gov.in). "
        f"IMPORTANT: Write your entire reply strictly in {lang_description}."
    )

    messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in (history or [])[-8:]:
        role = item.get("role")
        content = str(item.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content[:1200]})
    messages.append({"role": "user", "content": cleaned[:2000]})

    try:
        async with _create_async_groq_client(api_key) as client:
            for model_name in candidate_models:
                try:
                    completion = await client.chat.completions.create(
                        model=model_name,
                        temperature=0.25,
                        max_tokens=1000,
                        messages=messages,
                    )
                    reply_text = (completion.choices[0].message.content or "").strip()
                    if not reply_text:
                        continue
                    return {
                        "reply": reply_text,
                        "language": lang,
                        "usedGroq": True,
                        "aiModel": model_name,
                        "detectedRiskLevel": detected_risk,
                    }
                except (NotFoundError, BadRequestError):
                    continue
                except (APITimeoutError, RateLimitError, APIConnectionError):
                    break
                except APIError:
                    continue
    except Exception:
        pass

    return {
        "reply": _build_chat_fallback(cleaned, lang, detected_risk or "SAFE"),
        "language": lang,
        "usedGroq": False,
        "aiModel": candidate_models[0],
        "detectedRiskLevel": detected_risk,
    }


async def translate_text_with_groq(
    text: str,
    target_language: str = "en",
) -> Dict[str, Any]:
    """
    Translate dynamic scam warnings, pasted SMS messages, or community alerts into
    the requested regional language ('en', 'kn', 'hi', 'te') via Groq AI with safe fallback.
    """
    lang = _normalize_language(target_language)
    lang_description = SUPPORTED_LANGUAGES[lang]
    cleaned = (text or "").strip()

    if not cleaned:
        return {
            "translatedText": "",
            "targetLanguage": lang,
            "usedGroq": False,
            "aiModel": PRIMARY_GROQ_MODEL,
        }

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return {
            "translatedText": cleaned,
            "targetLanguage": lang,
            "usedGroq": False,
            "aiModel": PRIMARY_GROQ_MODEL,
        }

    configured_fallback = os.getenv("GROQ_TEXT_MODEL", "").strip()
    candidate_models = list(
        dict.fromkeys(
            m
            for m in (
                PRIMARY_GROQ_MODEL,
                configured_fallback,
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
            )
            if m
        )
    )

    system_prompt = (
        "You are a clear, accurate Indian cybersecurity translator helping everyday citizens and elders "
        "understand suspicious messages and scam warnings. "
        f"Translate the user's text faithfully into simple, natural {lang_description}. "
        "Preserve URLs, numbers (like 1930 or amounts), brand names (like BESCOM, SBI, CBI), and formatting cleanly. "
        "Return ONLY the translated text with no extra commentary."
    )

    try:
        async with _create_async_groq_client(api_key) as client:
            for model_name in candidate_models:
                try:
                    completion = await client.chat.completions.create(
                        model=model_name,
                        temperature=0.1,
                        max_tokens=1200,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": cleaned[:3000]},
                        ],
                    )
                    translated = (completion.choices[0].message.content or "").strip()
                    if not translated:
                        continue
                    return {
                        "translatedText": translated,
                        "targetLanguage": lang,
                        "usedGroq": True,
                        "aiModel": model_name,
                    }
                except (NotFoundError, BadRequestError):
                    continue
                except (APITimeoutError, RateLimitError, APIConnectionError):
                    break
                except APIError:
                    continue
    except Exception:
        pass

    return {
        "translatedText": cleaned,
        "targetLanguage": lang,
        "usedGroq": False,
        "aiModel": candidate_models[0],
    }
