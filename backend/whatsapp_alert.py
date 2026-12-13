"""
Twilio WhatsApp emergency SOS helper for KavachAI.

Loads Twilio credentials from backend/.env, sends urgent multilingual
Digital Arrest / cyber scam warnings to a trusted family contact, and
always returns a safe https://wa.me/... fallback link if delivery fails.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import quote

from dotenv import load_dotenv
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client

_ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=_ENV_PATH)

_LANGUAGE_ALIASES = {
    "en": "en",
    "english": "en",
    "kn": "kn",
    "kannada": "kn",
    "hi": "hi",
    "hindi": "hi",
    "te": "te",
    "telugu": "te",
}

_SOS_TEMPLATES = {
    "en": (
        "🚨 EMERGENCY KAVACHAI CYBER SOS 🚨\n"
        "{user_name} may currently be targeted by a {scam_type} / Digital Arrest scam.\n"
        "Please CALL {user_name} IMMEDIATELY and tell them to hang up the suspicious call and NOT transfer any money or share OTP/bank details.\n"
        "Report cyber fraud right away at 1930 or https://cybercrime.gov.in."
    ),
    "kn": (
        "🚨 ತುರ್ತು ಕವಚ್ AI ಸೈಬರ್ SOS ಎಚ್ಚರಿಕೆ 🚨\n"
        "{user_name} ಅವರು ಪ್ರಸ್ತುತ {scam_type} / ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆಗೆ ಒಳಗಾಗುತ್ತಿರಬಹುದು.\n"
        "ದಯವಿಟ್ಟು ತಕ್ಷಣ {user_name} ಅವರಿಗೆ ಕರೆ ಮಾಡಿ, ಅನುಮಾನಾಸ್ಪದ ಕರೆಯನ್ನು ಕಡಿತಗೊಳಿಸಲು ಮತ್ತು ಯಾವುದೇ ಹಣ ಅಥವಾ OTP/ಬ್ಯಾಂಕ್ ವಿವರಗಳನ್ನು ಕಳುಹಿಸದಂತೆ ತಿಳಿಸಿ.\n"
        "ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ https://cybercrime.gov.in ನಲ್ಲಿ ವರದಿ ಮಾಡಿ."
    ),
    "hi": (
        "🚨 आपातकालीन कवच AI साइबर SOS चेतावनी 🚨\n"
        "{user_name} इस समय {scam_type} / डिजिटल अरेस्ट स्कैम के निशाने पर हो सकते हैं।\n"
        "कृपया अभी {user_name} को कॉल करें और उन्हें संदिग्ध कॉल तुरंत काटने तथा कोई भी पैसा या OTP/बैंक जानकारी न भेजने के लिए कहें।\n"
        "तुरंत 1930 पर कॉल करें या https://cybercrime.gov.in पर रिपोर्ट करें।"
    ),
    "te": (
        "🚨 అత్యవసర కవచ్ AI సైబర్ SOS హెచ్చరిక 🚨\n"
        "{user_name} ప్రస్తుతం {scam_type} / డిజిటల్ అరెస్ట్ స్కామ్ బారిన పడే ప్రమాదంలో ఉన్నారు.\n"
        "దయచేసి వెంటనే {user_name} కు ఫోన్ చేసి, అనుమానాస్పద కాల్‌ను కట్ చేయమని మరియు ఎటువంటి డబ్బు గానీ OTP/బ్యాంక్ వివరాలు గానీ పంపవద్దని చెప్పండి.\n"
        "వెంటనే 1930కు కాల్ చేయండి లేదా https://cybercrime.gov.in లో ఫిర్యాదు చేయండి."
    ),
}


def _create_twilio_client(account_sid: str, auth_token: str) -> Client:
    """Factory hook for creating a Twilio REST Client (mockable in unit tests)."""
    return Client(account_sid, auth_token)


def format_whatsapp_phone(family_phone: str) -> Tuple[str, str]:
    """
    Normalize family_phone into ('whatsapp:+91...', '91...') tuple.
    Automatically prepends +91 for 10-digit Indian mobile numbers (or 11-digit 0-prefixed).
    Returns ('', '') if fewer than 10 valid digits are provided.
    """
    raw = str(family_phone or "").strip()
    if raw.lower().startswith("whatsapp:"):
        raw = raw[len("whatsapp:") :].strip()

    digits = re.sub(r"\D", "", raw)
    if len(digits) == 10:
        clean_digits = f"91{digits}"
    elif len(digits) == 11 and digits.startswith("0"):
        clean_digits = f"91{digits[1:]}"
    elif len(digits) >= 11:
        clean_digits = digits
    else:
        return "", ""

    return f"whatsapp:+{clean_digits}", clean_digits


def _normalize_from_number(from_number: str) -> str:
    cleaned = str(from_number or "").strip().strip("'\"")
    if not cleaned:
        return ""
    if cleaned.lower().startswith("whatsapp:"):
        cleaned = cleaned[len("whatsapp:") :].strip()
    digits = re.sub(r"\D", "", cleaned)
    return f"whatsapp:+{digits}" if digits else ""


def build_sos_whatsapp_message(
    user_name: str,
    scam_type: str,
    language: str = "en",
) -> str:
    """Compose an urgent multilingual WhatsApp SOS warning message."""
    lang_code = _LANGUAGE_ALIASES.get((language or "en").strip().lower(), "en")
    safe_user = (user_name or "").strip() or "Your family member"
    safe_scam = (scam_type or "").strip() or "Digital Arrest"
    template = _SOS_TEMPLATES.get(lang_code, _SOS_TEMPLATES["en"])
    return template.format(user_name=safe_user, scam_type=safe_scam)


def send_twilio_whatsapp_sos(
    family_phone: str,
    user_name: str,
    scam_type: str,
    language: str = "en",
) -> Dict[str, Any]:
    """
    Format family_phone (+91 auto-prefix + whatsapp:), send an urgent localized
    WhatsApp SOS alert via Twilio, and always build a fallback https://wa.me link.
    """
    load_dotenv(dotenv_path=_ENV_PATH, override=False)

    lang_code = _LANGUAGE_ALIASES.get((language or "en").strip().lower(), "en")
    message = build_sos_whatsapp_message(
        user_name=user_name,
        scam_type=scam_type,
        language=lang_code,
    )
    to_number, clean_digits = format_whatsapp_phone(family_phone)
    encoded_message = quote(message, safe="")
    fallback_url = (
        f"https://wa.me/{clean_digits}?text={encoded_message}"
        if clean_digits
        else f"https://wa.me/?text={encoded_message}"
    )

    sid = (os.getenv("TWILIO_ACCOUNT_SID") or "").strip()
    token = (os.getenv("TWILIO_AUTH_TOKEN") or "").strip()
    from_number = _normalize_from_number(os.getenv("TWILIO_WHATSAPP_FROM") or "")
    content_sid = (os.getenv("TWILIO_CONTENT_SID") or "").strip()

    friendly_fallback_msg = (
        "WhatsApp sandbox delivery unavailable for this contact — tap below to send your pre-filled SOS alert directly via WhatsApp."
    )

    if not to_number:
        return {
            "sent": False,
            "status": "invalid_phone",
            "sid": None,
            "to": "",
            "from": from_number,
            "language": lang_code,
            "message": message,
            "fallbackUrl": fallback_url,
            "error": "Please provide a valid 10-digit Indian phone number or E.164 number.",
        }

    if not sid or not token or not from_number:
        return {
            "sent": False,
            "status": "fallback",
            "sid": None,
            "to": to_number,
            "from": from_number,
            "language": lang_code,
            "message": message,
            "fallbackUrl": fallback_url,
            "error": friendly_fallback_msg,
        }

    if not from_number.startswith("whatsapp:"):
        from_number = _normalize_from_number(from_number)
    if not to_number.startswith("whatsapp:"):
        to_number, clean_digits = format_whatsapp_phone(to_number)

    try:
        client = _create_twilio_client(sid, token)
        try:
            tw_message = client.messages.create(
                from_=from_number,
                to=to_number,
                body=message,
            )
            return {
                "sent": True,
                "status": getattr(tw_message, "status", "queued") or "queued",
                "sid": getattr(tw_message, "sid", None),
                "to": to_number,
                "from": from_number,
                "language": lang_code,
                "message": message,
                "fallbackUrl": fallback_url,
                "error": None,
            }
        except TwilioRestException as exc:
            err_lower = (getattr(exc, "msg", None) or str(exc)).lower()
            should_retry_template = bool(content_sid) and (
                getattr(exc, "code", None) in (63016, 21654)
                or "contentsid" in err_lower
                or "session" in err_lower
                or "template" in err_lower
                or "24" in err_lower
            )
            if should_retry_template:
                tw_message = client.messages.create(
                    from_=from_number,
                    to=to_number,
                    content_sid=content_sid,
                    content_variables=json.dumps(
                        {
                            "1": "EMERGENCY CYBER SCAM SOS",
                            "2": "Call immediately - Digital Arrest alert",
                        }
                    ),
                )
                return {
                    "sent": True,
                    "status": getattr(tw_message, "status", "queued") or "queued",
                    "sid": getattr(tw_message, "sid", None),
                    "to": to_number,
                    "from": from_number,
                    "language": lang_code,
                    "message": message,
                    "fallbackUrl": fallback_url,
                    "error": None,
                }
            return {
                "sent": False,
                "status": "fallback",
                "sid": None,
                "to": to_number,
                "from": from_number,
                "language": lang_code,
                "message": message,
                "fallbackUrl": fallback_url,
                "error": friendly_fallback_msg,
            }
    except TwilioRestException:
        return {
            "sent": False,
            "status": "fallback",
            "sid": None,
            "to": to_number,
            "from": from_number,
            "language": lang_code,
            "message": message,
            "fallbackUrl": fallback_url,
            "error": friendly_fallback_msg,
        }
    except Exception:
        return {
            "sent": False,
            "status": "fallback",
            "sid": None,
            "to": to_number,
            "from": from_number,
            "language": lang_code,
            "message": message,
            "fallbackUrl": fallback_url,
            "error": friendly_fallback_msg,
        }
