import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import phonenumbers
from phonenumbers import (
    NumberParseException,
    PhoneNumberFormat,
    PhoneNumberType,
    carrier as pn_carrier,
    geocoder as pn_geocoder,
    timezone as pn_timezone,
)

from database import DB_PATH, get_reported_number_count, increment_reported_number


NUMBER_TYPE_LABELS: Dict[int, str] = {
    PhoneNumberType.MOBILE: "Mobile",
    PhoneNumberType.FIXED_LINE: "Fixed Line",
    PhoneNumberType.FIXED_LINE_OR_MOBILE: "Fixed Line or Mobile",
    PhoneNumberType.TOLL_FREE: "Toll-Free",
    PhoneNumberType.PREMIUM_RATE: "Premium Rate",
    PhoneNumberType.SHARED_COST: "Shared Cost",
    PhoneNumberType.VOIP: "VoIP",
    PhoneNumberType.PERSONAL_NUMBER: "Personal Number",
    PhoneNumberType.PAGER: "Pager",
    PhoneNumberType.UAN: "UAN",
    PhoneNumberType.VOICEMAIL: "Voicemail",
    PhoneNumberType.UNKNOWN: "Unknown / Invalid",
}

SPOOFED_INTL_COUNTRY_CODES: Dict[int, str] = {
    92: "Pakistan (+92)",
    880: "Bangladesh (+880)",
    881: "Global Satellite (+881)",
    882: "International Network (+882)",
    883: "International Network (+883)",
    62: "Indonesia (+62)",
    44: "United Kingdom (+44)",
    1: "United States / Canada (+1)",
}

INDIAN_AGENCY_KEYWORDS = (
    "india",
    "indian",
    "police",
    "cbi",
    "ed",
    "narcotics",
    "customs",
    "trai",
    "telecom",
    "rbi",
    "sbi",
    "hdfc",
    "icici",
    "axis",
    "bescom",
    "electricity",
    "aadhaar",
    "pan",
    "kyc",
    "courier",
    "fedex",
    "dhl",
    "bluedart",
    "parcel",
    "court",
    "warrant",
    "sim block",
    "digital arrest",
    "income tax",
    "cyber cell",
)

OFFICIAL_SHORT_HELPLINES = {"1930", "112", "100", "101", "108", "1091", "1098", "14448"}

_CALLER_LINE_RE = re.compile(
    r"(?:caller\s*(?:phone\s*)?number|phone\s*(?:number)?|from)\s*:\s*([^\n]+)",
    re.I,
)
_PHONE_CANDIDATE_RE = re.compile(r"(?:\+|00)?\d[\d\s().-]{4,18}\d")


def extract_phone_from_text(text: str) -> str:
    """Extract an explicit caller phone number from structured submission text if present."""
    raw = (text or "").strip()
    if not raw:
        return ""

    line_match = _CALLER_LINE_RE.search(raw)
    if line_match:
        candidate = line_match.group(1).strip()
        if any(ch.isdigit() for ch in candidate):
            return candidate

    num_match = _PHONE_CANDIDATE_RE.search(raw)
    return num_match.group(0).strip() if num_match else ""


def _clean_raw_digits(raw_phone: str) -> str:
    cleaned = re.sub(r"[\s().-]", "", (raw_phone or "").strip())
    if cleaned.startswith("00") and len(cleaned) > 4:
        cleaned = "+" + cleaned[2:]
    return cleaned


def _detect_trai_prefix(raw_clean: str, national_digits: str) -> Optional[str]:
    """Detect Indian TRAI 140 (promotional) or 160 (service/banking) telemarketer prefixes."""
    candidates = [national_digits]
    stripped = raw_clean.lstrip("+")
    if stripped.startswith("91") and len(stripped) > 10:
        candidates.append(stripped[2:])
    elif stripped.startswith("0") and len(stripped) > 10:
        candidates.append(stripped[1:])
    else:
        candidates.append(stripped)

    for num in candidates:
        if re.fullmatch(r"140\d{4,10}", num):
            return "140"
        if re.fullmatch(r"160\d{4,10}", num):
            return "160"
    return None


def _matches_flagged_intl_prefix(raw_clean: str, country_code: Optional[int]) -> Optional[str]:
    """Match explicit international codes (+92, +88/+880, +62, +44, +1) even for shortened test inputs."""
    if country_code and country_code in SPOOFED_INTL_COUNTRY_CODES:
        return SPOOFED_INTL_COUNTRY_CODES[country_code]
    if raw_clean.startswith("+92"):
        return "Pakistan (+92)"
    if raw_clean.startswith("+880"):
        return "Bangladesh (+880)"
    if raw_clean.startswith("+88"):
        return "International +88 Prefix (+88)"
    if raw_clean.startswith("+62"):
        return "Indonesia (+62)"
    if raw_clean.startswith("+44"):
        return "United Kingdom (+44)"
    if raw_clean.startswith("+1"):
        return "United States / Canada (+1)"
    return None


def _is_trivially_fake_number(digits_only: str) -> bool:
    if not digits_only:
        return False
    if len(digits_only) < 7 and digits_only not in OFFICIAL_SHORT_HELPLINES:
        return True
    if len(set(digits_only)) == 1 and len(digits_only) >= 5:
        return True
    if digits_only in {"112299", "123456", "1234567890", "0123456789", "9876543210"}:
        return True
    return False


def inspect_phone_number(
    phone_input: Optional[str],
    caller_script: str = "",
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Parse and inspect a phone number with Google's phonenumbers library,
    check TRAI telemarketer prefixes (140/160), international agency spoofing,
    validity, and community report history in SQLite scam_stats.db.
    """
    raw = (phone_input or "").strip() or extract_phone_from_text(caller_script)
    script_lower = (caller_script or "").lower()
    claims_indian_agency = any(kw in script_lower for kw in INDIAN_AGENCY_KEYWORDS)

    if not raw:
        return {
            "rawInput": "",
            "normalizedNumber": "",
            "e164": "",
            "isValid": False,
            "isPossible": False,
            "countryCode": "",
            "regionCode": "",
            "countryOrRegion": "No phone number provided",
            "carrier": "Unknown",
            "numberType": "Not Provided",
            "traiPrefix": None,
            "spoofedInternational": False,
            "communityReportCount": 0,
            "wasIncremented": False,
            "telecomScore": 0,
            "redFlags": [],
            "securityFlags": [],
        }

    raw_clean = _clean_raw_digits(raw)
    digits_only = re.sub(r"\D", "", raw_clean)
    normalized_key = raw_clean if raw_clean.startswith("+") else digits_only

    parsed = None
    parse_error = False
    is_valid = False
    is_possible = False
    country_code_int: Optional[int] = None
    region_code = ""
    country_or_region = ""
    carrier_name = ""
    num_type = PhoneNumberType.UNKNOWN
    type_label = "Unknown / Invalid"
    e164 = ""
    national_digits = ""

    try:
        parsed = phonenumbers.parse(raw_clean, "IN")
        is_possible = bool(phonenumbers.is_possible_number(parsed))
        is_valid = bool(phonenumbers.is_valid_number(parsed))
        country_code_int = parsed.country_code
        national_digits = str(parsed.national_number or "")
        region_code = phonenumbers.region_code_for_number(parsed) or ""
        country_or_region = pn_geocoder.description_for_number(parsed, "en") or ""
        carrier_name = pn_carrier.name_for_number(parsed, "en") or ""
        num_type = phonenumbers.number_type(parsed)
        type_label = NUMBER_TYPE_LABELS.get(num_type, "Unknown / Invalid")
        if is_possible:
            e164 = phonenumbers.format_number(parsed, PhoneNumberFormat.E164)
            normalized_key = e164
    except NumberParseException:
        parse_error = True

    trai_prefix = _detect_trai_prefix(raw_clean, national_digits)
    if trai_prefix == "140":
        type_label = "TRAI 140 Promotional Telemarketer"
        country_or_region = country_or_region or "India"
        region_code = region_code or "IN"
        country_code_int = country_code_int or 91
    elif trai_prefix == "160":
        type_label = "TRAI 160 Service / Banking Telemarketer"
        country_or_region = country_or_region or "India"
        region_code = region_code or "IN"
        country_code_int = country_code_int or 91

    if not country_or_region and region_code:
        country_or_region = "India" if region_code == "IN" else region_code
    if not country_or_region:
        country_or_region = "Unknown / Unverified"

    if parsed is not None and not carrier_name and region_code == "IN" and is_valid:
        carrier_name = "Indian Telecom Network"
    if not carrier_name:
        carrier_name = "Unknown / Unlisted"

    cc_str = f"+{country_code_int}" if country_code_int else ""
    tz_list = list(pn_timezone.time_zones_for_number(parsed)) if parsed and is_possible else []

    red_flags: List[str] = []
    security_flags: List[str] = []
    telecom_score = 10

    flagged_intl_label = _matches_flagged_intl_prefix(raw_clean, country_code_int)
    is_non_indian_code = bool(country_code_int and country_code_int != 91) or bool(flagged_intl_label)
    spoofed_international = False

    # 1. Invalid / Fake number check (unless TRAI 140/160 or known short helpline)
    is_official_helpline = digits_only in OFFICIAL_SHORT_HELPLINES and not raw_clean.startswith("+")
    if (
        (parse_error or not is_valid or _is_trivially_fake_number(digits_only))
        and trai_prefix is None
        and not is_official_helpline
    ):
        type_label = "Invalid / Fake Number"
        telecom_score = max(telecom_score, 76)
        red_flags.append(f"Invalid or fake caller number '{raw}' (fails telecom validation)")
        security_flags.append("Invalid / Fake Caller ID")

    # 2. TRAI 140 / 160 Telemarketer Prefixes
    if trai_prefix == "140":
        telecom_score = max(telecom_score, 48)
        red_flags.append("Indian TRAI 140 Promotional Telemarketer Prefix")
        security_flags.append("TRAI 140 Promotional Prefix")
    elif trai_prefix == "160":
        security_flags.append("TRAI 160 Service/Banking Prefix")
        if any(k in script_lower for k in ("otp", "upi", "pin", "transfer", "arrest", "block")):
            telecom_score = max(telecom_score, 72)
            red_flags.append("Suspicious script using TRAI 160 service prefix (never share OTP/PIN)")
        else:
            telecom_score = max(telecom_score, 32)
            red_flags.append("Indian TRAI 160 Banking/Service Telemarketer Prefix (verify caller)")

    # 3. Spoofed international numbers (+92, +88, +62, +44, +1) pretending to be Indian agencies
    if flagged_intl_label:
        if claims_indian_agency:
            spoofed_international = True
            telecom_score = max(telecom_score, 90)
            red_flags.append(
                f"Spoofed international number from {flagged_intl_label} impersonating an Indian authority or courier"
            )
            security_flags.append(f"Spoofed Foreign Number ({flagged_intl_label})")
        else:
            telecom_score = max(telecom_score, 62)
            red_flags.append(
                f"High-risk international calling prefix detected: {flagged_intl_label}"
            )
            security_flags.append(f"International Caller ({flagged_intl_label})")
    elif is_non_indian_code and claims_indian_agency:
        spoofed_international = True
        telecom_score = max(telecom_score, 85)
        red_flags.append(
            f"Foreign number ({cc_str or region_code}) claiming to represent an Indian agency or bank"
        )
        security_flags.append("Foreign Impersonation Caller")

    # 4. Number type checks (VoIP / Toll-Free / Premium Rate)
    if num_type == PhoneNumberType.VOIP:
        telecom_score = max(telecom_score, 58)
        red_flags.append("Internet VoIP caller ID detected (frequently used to spoof official numbers)")
        security_flags.append("VoIP Virtual Number")
    elif num_type == PhoneNumberType.PREMIUM_RATE:
        telecom_score = max(telecom_score, 70)
        red_flags.append("Premium-rate number detected")
        security_flags.append("Premium Rate Number")
    elif num_type == PhoneNumberType.TOLL_FREE and claims_indian_agency and is_non_indian_code:
        telecom_score = max(telecom_score, 68)
        security_flags.append("Foreign Toll-Free Impersonation")

    # 5. Community report count in SQLite scam_stats.db
    try:
        prior_reports = get_reported_number_count(normalized_key, db_path=db_path)
    except Exception:
        prior_reports = 0
    if prior_reports > 0:
        telecom_score = max(telecom_score, min(96, 65 + prior_reports * 8))
        red_flags.append(
            f"Reported {prior_reports} time(s) by KavachAI users as a scam/fraud caller"
        )
        security_flags.append(f"Community Reported ({prior_reports}x)")

    return {
        "rawInput": raw,
        "normalizedNumber": normalized_key,
        "e164": e164 or normalized_key,
        "isValid": is_valid or trai_prefix is not None or is_official_helpline,
        "isPossible": is_possible or trai_prefix is not None or is_official_helpline,
        "countryCode": cc_str,
        "regionCode": region_code or ("IN" if trai_prefix else ""),
        "countryOrRegion": country_or_region,
        "carrier": carrier_name,
        "numberType": type_label,
        "timeZones": tz_list[:2],
        "traiPrefix": trai_prefix,
        "spoofedInternational": spoofed_international,
        "communityReportCount": prior_reports,
        "wasIncremented": False,
        "telecomScore": min(100, telecom_score),
        "redFlags": red_flags,
        "securityFlags": security_flags,
    }


def record_high_risk_call_report(
    call_report: Dict[str, Any],
    scam_type: str = "Spam / Fraud Call",
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Increment the community report counter in scam_stats.db for a high-risk caller number."""
    phone_key = (call_report or {}).get("normalizedNumber", "").strip()
    if not phone_key:
        return call_report
    new_count = increment_reported_number(
        phone_key=phone_key,
        display_number=call_report.get("e164") or call_report.get("rawInput") or phone_key,
        scam_type=scam_type,
        country_code=call_report.get("countryCode") or "",
        region=call_report.get("countryOrRegion") or "",
        db_path=db_path,
    )
    updated = dict(call_report)
    updated["communityReportCount"] = new_count
    updated["wasIncremented"] = True
    return updated
