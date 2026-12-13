import asyncio
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple
from urllib.parse import quote

from dotenv import load_dotenv
import httpx
from groq import AsyncGroq, NotFoundError

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")


DarkwebRiskLevel = Literal["Low", "Medium", "High"]

HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/{prefix}"
XPOSEDORNOT_ANALYTICS_URL = "https://api.xposedornot.com/v1/breach-analytics"
XPOSEDORNOT_CHECK_URL = "https://api.xposedornot.com/v1/check-email/{email}"

LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "kn": "Kannada (ಕನ್ನಡ)",
    "hi": "Hindi (हिन्दी)",
    "te": "Telugu (తెలుగు)",
}

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_email_address(email: str) -> Optional[str]:
    cleaned = (email or "").strip().lower()
    if not cleaned or not EMAIL_REGEX.match(cleaned):
        return "Please enter a valid email address."
    return None


async def check_password_pwned_hibp(password: str) -> Dict[str, Any]:
    """
    Check password exposure using the Have I Been Pwned k-Anonymity API:
    1. Hash password locally with SHA-1 in Python.
    2. Send ONLY the first 5 hex characters to https://api.pwnedpasswords.com/range/{prefix}.
    3. Match the remaining suffix locally and return the exact real breach count.
    """
    if not password:
        raise ValueError("Password input cannot be empty.")

    sha1_hex = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix = sha1_hex[:5]
    suffix = sha1_hex[5:]

    url = HIBP_RANGE_URL.format(prefix=prefix)
    headers = {
        "Add-Padding": "true",
        "User-Agent": "KavachAI-Citizen-Cyber-Shield",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        body = resp.text

    matched_count = 0
    for line in body.splitlines():
        if ":" not in line:
            continue
        line_suffix, count_str = line.split(":", 1)
        if line_suffix.strip().upper() == suffix:
            try:
                matched_count = int(count_str.strip())
            except ValueError:
                matched_count = 0
            break

    return {
        "pwnedCount": matched_count,
        "sha1Prefix": prefix,
        "isCompromised": matched_count > 0,
    }


def _parse_xposedornot_analytics_payload(email: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Parse XposedOrNot /v1/breach-analytics JSON response into normalized structure."""
    if not isinstance(data, dict) or data.get("Error"):
        return {
            "email": email,
            "breachCount": 0,
            "breaches": [],
            "breachDetails": [],
            "exposedDataTypes": [],
            "firstBreach": "",
            "pastesCount": 0,
            "hasWeakPasswordExposure": False,
        }

    exposed_obj = data.get("ExposedBreaches")
    raw_details: List[Dict[str, Any]] = []
    if isinstance(exposed_obj, dict) and isinstance(exposed_obj.get("breaches_details"), list):
        raw_details = exposed_obj["breaches_details"]
    elif isinstance(data.get("breaches_details"), list):
        raw_details = data["breaches_details"]

    details: List[Dict[str, Any]] = []
    exposed_types_set = set()
    has_weak_password_exposure = False
    dates: List[str] = []

    for b in raw_details:
        if not isinstance(b, dict):
            continue
        xposed_data = str(b.get("xposed_data") or "")
        pwd_risk = str(b.get("password_risk") or "").lower()
        if pwd_risk in ("plaintext", "easytocrack", "unknown"):
            has_weak_password_exposure = True
        for part in re.split(r"[;,]", xposed_data):
            clean_part = part.strip()
            if clean_part:
                exposed_types_set.add(clean_part)
        x_date = str(b.get("xposed_date") or "").strip()
        if x_date:
            dates.append(x_date)

        details.append(
            {
                "name": str(b.get("breach") or ""),
                "domain": str(b.get("domain") or ""),
                "date": x_date,
                "industry": str(b.get("industry") or ""),
                "passwordRisk": str(b.get("password_risk") or ""),
                "exposedData": xposed_data,
                "records": int(b.get("xposed_records") or 0),
            }
        )

    summary_site = ""
    breaches_summary = data.get("BreachesSummary")
    if isinstance(breaches_summary, dict):
        summary_site = str(breaches_summary.get("site") or "")

    summary_names = [s.strip() for s in summary_site.split(";") if s.strip()]
    breach_names = list(
        dict.fromkeys([d["name"] for d in details if d["name"]] + summary_names)
    )

    pastes_count = 0
    pastes_summary = data.get("PastesSummary")
    if isinstance(pastes_summary, dict):
        try:
            pastes_count = int(pastes_summary.get("cnt") or 0)
        except (TypeError, ValueError):
            pastes_count = 0

    first_breach = min(dates) if dates else ""

    return {
        "email": email,
        "breachCount": len(breach_names),
        "breaches": breach_names,
        "breachDetails": details[:15],
        "exposedDataTypes": sorted(exposed_types_set)[:15],
        "firstBreach": first_breach,
        "pastesCount": pastes_count,
        "hasWeakPasswordExposure": has_weak_password_exposure,
    }


async def fetch_xposedornot_breaches(email: str) -> Dict[str, Any]:
    """Query the free public XposedOrNot API asynchronously using httpx."""
    clean_email = (email or "").strip().lower()
    headers = {"User-Agent": "KavachAI-Citizen-Cyber-Shield"}

    async with httpx.AsyncClient(timeout=12.0) as client:
        try:
            resp = await client.get(
                XPOSEDORNOT_ANALYTICS_URL,
                params={"email": clean_email},
                headers=headers,
            )
            if resp.status_code == 404:
                return _parse_xposedornot_analytics_payload(clean_email, {"Error": "Not found"})
            if resp.status_code == 200:
                return _parse_xposedornot_analytics_payload(clean_email, resp.json())
        except Exception:
            pass

        # Fallback to XposedOrNot v1 check-email endpoint via httpx
        check_url = XPOSEDORNOT_CHECK_URL.format(email=quote(clean_email, safe=""))
        resp2 = await client.get(check_url, headers=headers)
        if resp2.status_code == 404:
            return _parse_xposedornot_analytics_payload(clean_email, {"Error": "Not found"})
        resp2.raise_for_status()
        raw2 = resp2.json()
        raw_breaches = raw2.get("breaches") if isinstance(raw2, dict) else []
        flat_names: List[str] = []
        if isinstance(raw_breaches, list):
            for item in raw_breaches:
                if isinstance(item, list):
                    flat_names.extend(str(x).strip() for x in item if str(x).strip())
                elif str(item).strip():
                    flat_names.append(str(item).strip())
        unique_names = list(dict.fromkeys(flat_names))
        return {
            "email": clean_email,
            "breachCount": len(unique_names),
            "breaches": unique_names,
            "breachDetails": [{"name": b} for b in unique_names[:15]],
            "exposedDataTypes": [],
            "firstBreach": "",
            "pastesCount": 0,
            "hasWeakPasswordExposure": len(unique_names) >= 3,
        }


def _compute_baseline_risk(
    breach_info: Dict[str, Any],
    password_info: Optional[Dict[str, Any]] = None,
) -> DarkwebRiskLevel:
    pwned_count = int((password_info or {}).get("pwnedCount") or 0)
    if password_info is not None and not breach_info.get("breaches"):
        if pwned_count == 0:
            return "Low"
        if pwned_count >= 10:
            return "High"
        return "Medium"

    count = int(breach_info.get("breachCount", 0))
    if count <= 0 and pwned_count <= 0:
        return "Low"
    if pwned_count >= 10:
        return "High"

    exposed_lower = " ".join(breach_info.get("exposedDataTypes", [])).lower()
    sensitive_hit = any(
        kw in exposed_lower
        for kw in ("password", "bank", "credit", "card", "phone", "aadhaar", "ssn")
    )
    if (
        count >= 3
        or breach_info.get("hasWeakPasswordExposure")
        or (count >= 2 and sensitive_hit)
        or pwned_count > 0
    ):
        return "High"
    return "Medium"


def _fallback_password_guidance(
    risk_level: DarkwebRiskLevel,
    pwned_count: int,
    language: str,
) -> Tuple[str, List[str]]:
    if risk_level == "Low":
        summaries = {
            "en": "Good news: this password was found 0 times in known data breaches checked via Have I Been Pwned k-Anonymity. Keep using a unique password for every sensitive account and enable 2FA.",
            "kn": "ಶುಭ ಸುದ್ದಿ: Have I Been Pwned ಪರಿಶೀಲನೆಯಲ್ಲಿ ಈ ಪಾಸ್‌ವರ್ಡ್ ಯಾವುದೇ ಡೇಟಾ ಸೋರಿಕೆಯಲ್ಲಿ (0 ಬಾರಿ) ಕಂಡುಬಂದಿಲ್ಲ. ಪ್ರತಿ ಖಾತೆಗೂ ಪ್ರತ್ಯೇಕ ಬಲವಾದ ಪಾಸ್‌ವರ್ಡ್ ಬಳಸಿ ಮತ್ತು 2FA ಆನ್ ಮಾಡಿ.",
            "hi": "अच्छी खबर: Have I Been Pwned k-Anonymity जांच में यह पासवर्ड किसी भी डेटा ब्रीच में (0 बार) नहीं मिला। हर जरूरी खाते के लिए अलग मजबूत पासवर्ड रखें और 2FA चालू रखें।",
            "te": "శుభవార్త: Have I Been Pwned తనిఖీలో ఈ పాస్‌వర్డ్ ఏ డేటా లీక్‌లోనూ (0 సార్లు) కనిపించలేదు. ప్రతి ముఖ్యమైన ఖాతాకు వేర్వేరు బలమైన పాస్‌వర్డ్ వాడండి మరియు 2FA ఆన్ చేయండి.",
        }
        steps = {
            "en": [
                "Use a unique passphrase of 12+ characters for each banking, email, and UPI login.",
                "Turn on app-based Two-Factor Authentication (2FA) wherever available.",
                "Never share passwords or OTPs with callers, SMS links, or unknown apps.",
            ],
            "kn": [
                "ಬ್ಯಾಂಕಿಂಗ್, ಇಮೇಲ್ ಮತ್ತು UPI ಖಾತೆಗಳಿಗೆ ಪ್ರತ್ಯೇಕ 12+ ಅಕ್ಷರಗಳ ಪಾಸ್‌ವರ್ಡ್ ಬಳಸಿ.",
                "ಲಭ್ಯವಿರುವ ಎಲ್ಲಾ ಖಾತೆಗಳಲ್ಲಿ Two-Factor Authentication (2FA) ಆನ್ ಮಾಡಿ.",
                "ಕರೆ ಮಾಡುವವರು, SMS ಲಿಂಕ್ ಅಥವಾ ಅಪರಿಚಿತ ಆ್ಯಪ್‌ಗಳೊಂದಿಗೆ ಪಾಸ್‌ವರ್ಡ್ ಅಥವಾ OTP ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
            ],
            "hi": [
                "बैंकिंग, ईमेल और UPI खातों के लिए अलग 12+ अक्षरों का मजबूत पासवर्ड उपयोग करें।",
                "जहां भी उपलब्ध हो, ऐप-आधारित टू-फैक्टर ऑथेंटिकेशन (2FA) चालू करें।",
                "कॉलर, SMS लिंक या अनजान ऐप के साथ कभी भी पासवर्ड या OTP साझा न करें।",
            ],
            "te": [
                "బ్యాంకింగ్, ఇమెయిల్ మరియు UPI ఖాతాలకు వేర్వేరు 12+ అక్షరాల బలమైన పాస్‌వర్డ్‌లు వాడండి.",
                "అందుబాటులో ఉన్న అన్ని ఖాతాలలో Two-Factor Authentication (2FA) ఆన్ చేయండి.",
                "కాలర్‌లు, SMS లింక్‌లు లేదా తెలియని యాప్‌లతో పాస్‌వర్డ్ లేదా OTP పంచుకోవద్దు.",
            ],
        }
    else:
        summaries = {
            "en": f"Warning: this exact password appeared {pwned_count:,} time(s) in known public data breaches, making it unsafe against automated login attacks. Replace it everywhere immediately with a fresh, unique password.",
            "kn": f"ಎಚ್ಚರಿಕೆ: ಈ ಪಾಸ್‌ವರ್ಡ್ ಸಾರ್ವಜನಿಕ ಡೇಟಾ ಸೋರಿಕೆಗಳಲ್ಲಿ {pwned_count:,} ಬಾರಿ ಕಾಣಿಸಿಕೊಂಡಿದೆ, ಆದ್ದರಿಂದ ಇದು ಸುರಕ್ಷಿತವಾಗಿಲ್ಲ. ತಕ್ಷಣವೇ ಇದನ್ನು ಬದಲಾಯಿಸಿ ಹೊಸ ಪ್ರತ್ಯೇಕ ಪಾಸ್‌ವರ್ಡ್ ಇಟ್ಟುಕೊಳ್ಳಿ.",
            "hi": f"चेतावनी: यह पासवर्ड सार्वजनिक डेटा ब्रीच में {pwned_count:,} बार लीक हो चुका है और हैकर्स की सूची में शामिल हो सकता है। इसे तुरंत हर जगह से बदलकर नया अनोखा पासवर्ड लगाएं।",
            "te": f"హెచ్చరిక: ఈ పాస్‌వర్డ్ పబ్లిక్ డేటా లీక్‌లలో {pwned_count:,} సార్లు బయటపడింది, కాబట్టి ఇది సురక్షితం కాదు. వెంటనే అన్ని ఖాతాలలో దీనిని మార్చి కొత్త ప్రత్యేక పాస్‌వర్డ్ పెట్టుకోండి.",
        }
        steps = {
            "en": [
                "Stop using this password immediately and change it on email, banking, and shopping sites.",
                "Create a long unique passphrase not used on any other website.",
                "Enable Two-Factor Authentication (2FA) so leaked passwords alone cannot open your account.",
            ],
            "kn": [
                "ಈ ಪಾಸ್‌ವರ್ಡ್ ಬಳಕೆಯನ್ನು ತಕ್ಷಣ ನಿಲ್ಲಿಸಿ ಮತ್ತು ಇಮೇಲ್ ಹಾಗೂ ಬ್ಯಾಂಕ್ ಖಾತೆಗಳಲ್ಲಿ ಬದಲಾಯಿಸಿ.",
                "ಬೇರೆ ಯಾವುದೇ ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ಬಳಸದ ಹೊಸ ದೀರ್ಘ ಪಾಸ್‌ವರ್ಡ್ ರಚಿಸಿ.",
                "ನಿಮ್ಮ ಖಾತೆಗೆ Two-Factor Authentication (2FA) ಕಡ್ಡಾಯವಾಗಿ ಆನ್ ಮಾಡಿ.",
            ],
            "hi": [
                "इस पासवर्ड का उपयोग तुरंत बंद करें और ईमेल, बैंकिंग व शॉपिंग खातों में इसे बदलें।",
                "एक नया और लंबा अनोखा पासवर्ड बनाएं जो किसी अन्य साइट पर इस्तेमाल न हुआ हो।",
                "अपने मुख्य खातों पर टू-फैक्टर ऑथेंटिकेशन (2FA) तुरंत चालू करें।",
            ],
            "te": [
                "ఈ పాస్‌వర్డ్ వాడటం వెంటనే ఆపేసి ఇమెయిల్, బ్యాంకింగ్ మరియు షాపింగ్ ఖాతాలలో మార్చండి.",
                "వేరే ఏ వెబ్‌సైట్‌లోనూ వాడని కొత్త పొడవైన పాస్‌వర్డ్‌ను సృష్టించండి.",
                "ఖాతాలకు అదనపు రక్షణ కోసం Two-Factor Authentication (2FA) ఆన్ చేయండి.",
            ],
        }

    lang = language if language in summaries else "en"
    return summaries[lang], steps[lang]


def _fallback_darkweb_guidance(
    risk_level: DarkwebRiskLevel,
    breach_count: int,
    language: str,
) -> Tuple[str, List[str]]:
    if risk_level == "Low":
        summaries = {
            "en": "Good news: this email address was not found in any known public data breaches tracked by XposedOrNot. Continue practicing strong password hygiene to stay protected.",
            "kn": "ಶುಭ ಸುದ್ದಿ: ನಿಮ್ಮ ಇಮೇಲ್ ವಿಳಾಸವು XposedOrNot ನಲ್ಲಿರುವ ಯಾವುದೇ ತಿಳಿದಿರುವ ಡೇಟಾ ಸೋರಿಕೆಯಲ್ಲಿ ಕಂಡುಬಂದಿಲ್ಲ. ಸುರಕ್ಷಿತವಾಗಿರಲು ಬಲವಾದ ಪಾಸ್‌ವರ್ಡ್ ಬಳಸಿ.",
            "hi": "अच्छी खबर: आपका ईमेल पता XposedOrNot के किसी भी ज्ञात डेटा ब्रीच में नहीं मिला है। सुरक्षित रहने के लिए मजबूत पासवर्ड का उपयोग जारी रखें।",
            "te": "శుభవార్త: మీ ఇమెయిల్ చిరునామా XposedOrNot లోని తెలిసిన డేటా లీక్‌లలో కనిపించలేదు. సురక్షితంగా ఉండటానికి బలమైన పాస్‌వర్డ్ ఉపయోగించండి.",
        }
        steps = {
            "en": [
                "Use a unique, strong password for every important account (banking, email, UPI).",
                "Enable Two-Factor Authentication (2FA) via an authenticator app on your primary email.",
                "Never click unexpected password-reset or KYC links sent via SMS or WhatsApp.",
            ],
            "kn": [
                "ಬ್ಯಾಂಕಿಂಗ್ ಮತ್ತು ಇಮೇಲ್ ಖಾತೆಗಳಿಗೆ ಪ್ರತ್ಯೇಕ, ಬಲವಾದ ಪಾಸ್‌ವರ್ಡ್ ಬಳಸಿ.",
                "ನಿಮ್ಮ ಪ್ರಾಥಮಿಕ ಇಮೇಲ್‌ಗೆ Two-Factor Authentication (2FA) ಆನ್ ಮಾಡಿ.",
                "SMS ಅಥವಾ WhatsApp ನಲ್ಲಿ ಬರುವ ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್‌ಗಳನ್ನು ಕ್ಲಿಕ್ ಮಾಡಬೇಡಿ.",
            ],
            "hi": [
                "बैंकिंग, ईमेल और UPI खातों के लिए अलग और मजबूत पासवर्ड का उपयोग करें।",
                "अपने मुख्य ईमेल खाते पर टू-फैक्टर ऑथेंटिकेशन (2FA) चालू करें।",
                "SMS या WhatsApp पर आने वाले अनजान पासवर्ड-रीसेट या KYC लिंक पर क्लिक न करें।",
            ],
            "te": [
                "బ్యాంకింగ్, ఇమెయిల్ మరియు UPI ఖాతాలకు వేర్వేరు బలమైన పాస్‌వర్డ్‌లను ఉపయోగించండి.",
                "మీ ప్రధాన ఇమెయిల్ ఖాతాకు Two-Factor Authentication (2FA) ఎనేబుల్ చేయండి.",
                "SMS లేదా WhatsApp ద్వారా వచ్చే అనుమానాస్పద లింక్‌లను ఎప్పుడూ క్లిక్ చేయవద్దు.",
            ],
        }
    else:
        summaries = {
            "en": f"This email appeared in {breach_count} known data breach(es), meaning attackers may attempt credential stuffing or targeted phishing. Change reused passwords immediately and lock down your primary inbox.",
            "kn": f"ಈ ಇಮೇಲ್ {breach_count} ತಿಳಿದಿರುವ ಡೇಟಾ ಸೋರಿಕೆಗಳಲ್ಲಿ ಕಂಡುಬಂದಿದೆ. ತಕ್ಷಣವೇ ನಿಮ್ಮ ಪಾಸ್‌ವರ್ಡ್‌ಗಳನ್ನು ಬದಲಾಯಿಸಿ ಮತ್ತು ಇಮೇಲ್ ಖಾತೆಯನ್ನು ಸುರಕ್ಷಿತಗೊಳಿಸಿ.",
            "hi": f"यह ईमेल {breach_count} ज्ञात डेटा ब्रीच में पाया गया है, जिससे फिशिंग और अकाउंट हैकिंग का खतरा बढ़ जाता है। तुरंत अपने पासवर्ड बदलें और 2FA सक्षम करें।",
            "te": f"ఈ ఇమెయిల్ {breach_count} తెలిసిన డేటా లీక్‌లలో బయటపడింది. వెంటనే మీ పాస్‌వర్డ్‌లను మార్చండి మరియు 2FA ఆన్ చేయండి.",
        }
        steps = {
            "en": [
                "Immediately change passwords on your primary email and any bank/UPI site where you reused the same password.",
                "Enable app-based Two-Factor Authentication (2FA) on your email, banking, and social accounts.",
                "Watch out for targeted phishing emails or fake 'security alert' calls using your leaked details.",
            ],
            "kn": [
                "ನಿಮ್ಮ ಇಮೇಲ್ ಮತ್ತು ಅದೇ ಪಾಸ್‌ವರ್ಡ್ ಬಳಸಿದ ಬ್ಯಾಂಕ್/UPI ಖಾತೆಗಳ ಪಾಸ್‌ವರ್ಡ್ ಅನ್ನು ತಕ್ಷಣ ಬದಲಾಯಿಸಿ.",
                "ಇಮೇಲ್ ಮತ್ತು ಬ್ಯಾಂಕಿಂಗ್ ಖಾತೆಗಳಲ್ಲಿ Two-Factor Authentication (2FA) ಆನ್ ಮಾಡಿ.",
                "ಸೋರಿಕೆಯಾದ ಮಾಹಿತಿಯನ್ನು ಬಳಸುವ ನಕಲಿ 'ಸೆಕ್ಯುರಿಟಿ ಅಲರ್ಟ್' ಕರೆಗಳು ಮತ್ತು ಫಿಶಿಂಗ್ ಇಮೇಲ್‌ಗಳ ಬಗ್ಗೆ ಎಚ್ಚರದಿಂದಿರಿ.",
            ],
            "hi": [
                "अपने मुख्य ईमेल और उन सभी बैंक/UPI खातों का पासवर्ड तुरंत बदलें जहां यही पासवर्ड उपयोग हुआ था।",
                "ईमेल, बैंकिंग और सोशल मीडिया खातों पर ऐप-आधारित 2FA (टू-फैक्टर ऑथेंटिकेशन) चालू करें।",
                "लीक हुई जानकारी का उपयोग करके आने वाले नकली 'सिक्योरिटी अलर्ट' ईमेल या कॉल से सावधान रहें।",
            ],
            "te": [
                "మీ ప్రధాన ఇమెయిల్ మరియు అదే పాస్‌వర్డ్ వాడిన బ్యాంక్/UPI ఖాతాల పాస్‌వర్డ్‌లను వెంటనే మార్చండి.",
                "ఇమెయిల్, బ్యాంకింగ్ మరియు సోషల్ ఖాతాలకు యాప్-ఆధారిత 2FA ఆన్ చేయండి.",
                "లీక్ అయిన వివరాలతో వచ్చే నకిలీ 'సెక్యూరిటీ అలర్ట్' ఇమెయిల్స్ లేదా కాల్స్ పట్ల అప్రమత్తంగా ఉండండి.",
            ],
        }

    lang = language if language in summaries else "en"
    return summaries[lang], steps[lang]


async def analyze_darkweb_exposure(
    email: Optional[str] = None,
    password: Optional[str] = None,
    language: str = "en",
) -> Dict[str, Any]:
    """
    Run real breach checks:
    - Email check via XposedOrNot free public API (httpx) + Groq AI summary of exposed data types.
    - Password check via HIBP k-Anonymity API (local SHA-1, only 5-char prefix transmitted) + Groq advice.
    """
    cleaned_email = (email or "").strip().lower()
    raw_password = password or ""
    has_email = bool(cleaned_email)
    has_password = bool(raw_password)

    lang = (language or "en").strip().lower()
    if lang not in LANGUAGE_NAMES:
        lang = "en"

    check_type: Literal["email", "password", "both"] = (
        "both" if has_email and has_password else "password" if has_password else "email"
    )

    email_task = (
        fetch_xposedornot_breaches(cleaned_email)
        if has_email
        else asyncio.sleep(
            0,
            result={
                "email": "",
                "breachCount": 0,
                "breaches": [],
                "breachDetails": [],
                "exposedDataTypes": [],
                "firstBreach": "",
                "pastesCount": 0,
                "hasWeakPasswordExposure": False,
            },
        )
    )
    pwd_task = (
        check_password_pwned_hibp(raw_password)
        if has_password
        else asyncio.sleep(0, result=None)
    )

    breach_info, password_info = await asyncio.gather(email_task, pwd_task)

    pwned_count = (
        int(password_info["pwnedCount"]) if isinstance(password_info, dict) else None
    )
    sha1_prefix = (
        str(password_info["sha1Prefix"]) if isinstance(password_info, dict) else None
    )

    baseline_risk = _compute_baseline_risk(breach_info, password_info=password_info)
    if check_type == "password":
        fallback_summary, fallback_steps = _fallback_password_guidance(
            baseline_risk, pwned_count or 0, lang
        )
    else:
        fallback_summary, fallback_steps = _fallback_darkweb_guidance(
            baseline_risk, breach_info["breachCount"], lang
        )

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    used_groq = False
    ai_model = (
        os.getenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile").strip()
        or "llama-3.3-70b-versatile"
    )
    risk_level: DarkwebRiskLevel = baseline_risk
    summary = fallback_summary
    recovery_steps = fallback_steps

    if api_key and api_key != "your_groq_api_key_here":
        lang_label = LANGUAGE_NAMES.get(lang, "English")
        candidates = list(
            dict.fromkeys(
                [
                    ai_model,
                    "llama-3.3-70b-versatile",
                    "openai/gpt-oss-120b",
                    "openai/gpt-oss-20b",
                ]
            )
        )
        password_prompt_line = (
            f"HIBP k-Anonymity Password Exposure Count: {pwned_count} breach occurrences (password itself never sent)\n"
            if pwned_count is not None
            else ""
        )
        prompt = (
            f"Target output language: {lang_label}\n"
            f"Check type: {check_type}\n"
            f"{password_prompt_line}"
            f"Email Breach count (XposedOrNot): {breach_info['breachCount']}\n"
            f"Breached services: {breach_info['breaches'][:15]}\n"
            f"Exposed data types: {breach_info['exposedDataTypes']}\n"
            f"First breach date: {breach_info['firstBreach'] or 'None'}\n"
            f"Pastes count: {breach_info['pastesCount']}\n"
            f"Baseline risk estimate: {baseline_risk}\n\n"
            "Return ONLY valid JSON with these exact keys:\n"
            "{\n"
            '  "riskLevel": "Low" | "Medium" | "High",\n'
            '  "summary": "<2-sentence plain-language breach risk summary explaining exposed data types or password breach count in target language>",\n'
            '  "recoverySteps": ["<step 1 in target language>", "<step 2 in target language>", "<step 3 in target language>"]\n'
            "}\n"
            "Provide EXACTLY 3 concrete, actionable recovery steps."
        )
        try:
            async with AsyncGroq(api_key=api_key, timeout=8.0) as client:
                for candidate in candidates:
                    try:
                        completion = await client.chat.completions.create(
                            model=candidate,
                            temperature=0.1,
                            max_tokens=1000,
                            response_format={"type": "json_object"},
                            messages=[
                                {
                                    "role": "system",
                                    "content": (
                                        "You are KavachAI, a consumer cybersecurity advisor. "
                                        "Summarize email/password breach exposure clearly, highlight exposed data types, and provide 3 actionable recovery steps."
                                    ),
                                },
                                {"role": "user", "content": prompt},
                            ],
                        )
                        raw = json.loads(completion.choices[0].message.content or "{}")
                        raw_risk = str(raw.get("riskLevel") or baseline_risk).strip().capitalize()
                        if raw_risk in ("Low", "Medium", "High"):
                            risk_level = raw_risk  # type: ignore[assignment]
                        if raw.get("summary"):
                            summary = str(raw["summary"]).strip()
                        steps = raw.get("recoverySteps")
                        if isinstance(steps, list) and len(steps) >= 3:
                            recovery_steps = [str(s).strip() for s in steps if str(s).strip()][:3]
                        used_groq = True
                        ai_model = candidate
                        break
                    except NotFoundError:
                        continue
        except Exception:
            pass

    reported_breach_count = (
        pwned_count
        if check_type == "password" and pwned_count is not None
        else breach_info["breachCount"]
    )
    exposed_types = list(breach_info["exposedDataTypes"])
    if pwned_count and pwned_count > 0 and "Passwords (HIBP)" not in exposed_types:
        exposed_types.insert(0, f"Password Exposed ({pwned_count:,}x)")

    return {
        "email": cleaned_email,
        "checkType": check_type,
        "pwnedCount": pwned_count,
        "sha1Prefix": sha1_prefix,
        "riskLevel": risk_level,
        "breachCount": reported_breach_count,
        "breaches": breach_info["breaches"],
        "breachDetails": breach_info["breachDetails"],
        "exposedDataTypes": exposed_types[:15],
        "pastesCount": breach_info["pastesCount"],
        "summary": summary,
        "recoverySteps": recovery_steps[:3],
        "language": lang,
        "usedGroq": used_groq,
        "aiModel": ai_model,
    }
