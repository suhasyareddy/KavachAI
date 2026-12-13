import re
from typing import Any, Dict, List, Optional


# Official Indian Bank 6-character TRAI DLT Sender Suffixes -> Bank Names
INDIAN_BANK_DLT_HEADERS: Dict[str, str] = {
    "HDFCBK": "HDFC Bank",
    "HDFCCC": "HDFC Bank Credit Card",
    "HDFCAL": "HDFC Bank Alerts",
    "SBIINB": "State Bank of India (SBI Internet Banking)",
    "SBIPSG": "State Bank of India (SBI Payment Gateway)",
    "SBICRD": "SBI Card",
    "SBIUPI": "State Bank of India (SBI UPI)",
    "SBMSMS": "State Bank of India",
    "CBSSBI": "State Bank of India (CBS)",
    "ICICIB": "ICICI Bank",
    "ICICIC": "ICICI Bank Credit Card",
    "ICICIU": "ICICI Bank UPI",
    "AXISBK": "Axis Bank",
    "AXISCC": "Axis Bank Credit Card",
    "CANBNK": "Canara Bank",
    "KOTAKB": "Kotak Mahindra Bank",
    "KOTAKC": "Kotak Credit Card",
    "PNBSMS": "Punjab National Bank (PNB)",
    "PNBBNK": "Punjab National Bank (PNB)",
    "BOBTXN": "Bank of Baroda",
    "BOBSMS": "Bank of Baroda",
    "UNIONB": "Union Bank of India",
    "UBISMS": "Union Bank of India",
    "INDUSB": "IndusInd Bank",
    "YESBNK": "YES Bank",
    "IDFCFB": "IDFC FIRST Bank",
    "FEDBNK": "Federal Bank",
    "SCBANK": "Standard Chartered Bank India",
    "CITIBK": "Citibank India",
    "HSBCIN": "HSBC Bank India",
    "PAYTMB": "Paytm Payments Bank",
    "AIRBNK": "Airtel Payments Bank",
    "IOBCHN": "Indian Overseas Bank",
    "INDBNK": "Indian Bank",
    "UCOBNK": "UCO Bank",
    "CENTBK": "Central Bank of India",
    "MAHABK": "Bank of Maharashtra",
    "KARNBL": "Karnataka Bank",
    "KBLSMS": "Karnataka Bank",
    "RBLBNK": "RBL Bank",
    "AUFINB": "AU Small Finance Bank",
    "JKBANK": "Jammu & Kashmir Bank",
    "SIBSMS": "South Indian Bank",
    "CUBANK": "City Union Bank",
    "DBSSMS": "DBS Bank India",
    "BANDHN": "Bandhan Bank",
    "BFLIND": "Bajaj Finserv",
    "NPCIUP": "NPCI / BHIM UPI",
}

# TRAI DLT SMS header formats: XX-XXXXXX or XX-XXXXXX-S/-T/-P/-G or standalone bank code
_DLT_WITH_PREFIX_RE = re.compile(
    r"\b([A-Z]{2})-([A-Z0-9]{6})(?:-(?:S|T|P|G))?\b",
    re.I,
)
_SENDER_LINE_RE = re.compile(
    r"(?:sender(?:\s*(?:id|header|number))?|header|from)\s*:\s*([^\n]+)",
    re.I,
)
_TEN_DIGIT_MOBILE_RE = re.compile(
    r"(?<!\d)(?:\+91[\s.-]?|0?91[\s.-]?|0)?([6-9]\d{4}[\s.-]?\d{5})(?!\d)"
)

UPI_TRAP_PATTERNS: List[tuple[str, re.Pattern[str]]] = [
    (
        "Enter UPI PIN to receive money / cashback trap",
        re.compile(
            r"(?:enter|put|type|submit|verify)\s+(?:your\s+)?(?:upi\s*)?pin\s+(?:to|for)\s+(?:receive|get|claim|accept|credit|refund|cashback)",
            re.I,
        ),
    ),
    (
        "Approve UPI collect request to 'cancel' or 'stop' debit trap",
        re.compile(
            r"(?:approve|accept|confirm|click)\s+(?:the\s+)?(?:upi\s+)?collect\s*request(?:\s+to\s+(?:cancel|stop|reverse|block|receive))?",
            re.I,
        ),
    ),
    (
        "Share / forward OTP to cancel unauthorized debit trap",
        re.compile(
            r"(?:share|send|forward|enter|provide|tell)\s+(?:the\s+)?(?:\d{4,6}[-\s]?digit\s+)?otp\s+(?:to|for)\s+(?:cancel|stop|reverse|block|avoid|verify)",
            re.I,
        ),
    ),
    (
        "Scan QR code or open link to receive funds / refund trap",
        re.compile(
            r"(?:scan\s+(?:this\s+)?qr|click\s+(?:here|link)\s+to\s+(?:receive|claim|cancel|reverse|kyc))",
            re.I,
        ),
    ),
    (
        "Fake debit cancellation / urgent KYC freeze threat",
        re.compile(
            r"(?:cancel\s+(?:your\s+)?debit|stop\s+unauthorized\s+debit|account\s+(?:will\s+be\s+)?(?:blocked|frozen|suspended))",
            re.I,
        ),
    ),
]


def _extract_sender_candidate(sender_header: Optional[str], message_text: str) -> str:
    explicit = (sender_header or "").strip()
    if explicit:
        return explicit

    raw = (message_text or "").strip()
    if not raw:
        return ""

    line_match = _SENDER_LINE_RE.search(raw)
    if line_match:
        return line_match.group(1).strip()

    dlt_match = _DLT_WITH_PREFIX_RE.search(raw)
    if dlt_match:
        return dlt_match.group(0).upper()

    mobile_match = _TEN_DIGIT_MOBILE_RE.search(raw)
    if mobile_match:
        return mobile_match.group(0).strip()

    return ""


def _parse_dlt_header(candidate: str) -> Optional[Dict[str, Any]]:
    cleaned = (candidate or "").strip().upper()
    if not cleaned:
        return None

    m = _DLT_WITH_PREFIX_RE.search(cleaned)
    if m:
        entity_code = m.group(2).upper()
        full_header = m.group(0).upper()
        return {
            "fullHeader": full_header,
            "operatorCircle": m.group(1).upper(),
            "entityCode": entity_code,
            "bankName": INDIAN_BANK_DLT_HEADERS.get(entity_code, ""),
        }

    # Also recognize exact known 6-char bank code even if user omitted XX- operator prefix
    compact = re.sub(r"[^A-Z0-9]", "", cleaned)
    if compact in INDIAN_BANK_DLT_HEADERS:
        return {
            "fullHeader": compact,
            "operatorCircle": "",
            "entityCode": compact,
            "bankName": INDIAN_BANK_DLT_HEADERS[compact],
        }
    return None


def inspect_bank_sms(
    sender_header: Optional[str],
    message_text: str = "",
) -> Dict[str, Any]:
    """
    Verify Indian banking SMS & OTP alerts against TRAI DLT rules and UPI collect traps:
      1. Detect 10-digit regular mobile numbers (instant HIGH_RISK red flag for bank/OTP SMS).
      2. Validate official 6-character TRAI DLT headers (XX-XXXXXX like HDFCBK, SBIINB, ICICIB, AXISBK, CANBNK, KOTAKB, PNBSMS).
      3. Detect UPI collect-request & fake OTP cancellation traps in message body.
    """
    raw_sender = _extract_sender_candidate(sender_header, message_text)
    text = (message_text or "").strip()
    text_lower = text.lower()

    dlt_info = _parse_dlt_header(raw_sender)

    # Check if either the sender header OR any embedded contact in a bank alert is a 10-digit mobile number
    sender_mobile_match = _TEN_DIGIT_MOBILE_RE.search(raw_sender) if raw_sender else None
    body_mobile_matches = _TEN_DIGIT_MOBILE_RE.findall(text)

    is_personal_mobile = bool(sender_mobile_match) or (
        dlt_info is None and bool(body_mobile_matches)
    )
    if dlt_info is not None and sender_mobile_match is None and body_mobile_matches:
        # Rare spoofed edge: header looks DLT-like, yet body urges calling a personal 10-digit mobile number
        body_has_personal_callback = True
    else:
        body_has_personal_callback = False

    detected_traps: List[str] = []
    for trap_label, pattern in UPI_TRAP_PATTERNS:
        if pattern.search(text):
            detected_traps.append(trap_label)

    # Broader fallback cue checks for paraphrases of UPI collect / PIN traps
    if (
        ("upi" in text_lower and "pin" in text_lower and any(w in text_lower for w in ("receive", "credit", "cashback", "refund", "claim")))
        and "Enter UPI PIN to receive money / cashback trap" not in detected_traps
    ):
        detected_traps.append("Enter UPI PIN to receive money / cashback trap")

    if (
        ("collect" in text_lower and "upi" in text_lower and any(w in text_lower for w in ("approve", "accept", "cancel", "stop")))
        and "Approve UPI collect request to 'cancel' or 'stop' debit trap" not in detected_traps
    ):
        detected_traps.append("Approve UPI collect request to 'cancel' or 'stop' debit trap")

    red_flags: List[str] = []
    security_flags: List[str] = []
    header_type = "NOT_PROVIDED"
    matched_header = ""
    matched_bank_name = ""
    is_official_dlt = False
    bank_sms_score = 15

    if is_personal_mobile:
        mobile_display = (
            sender_mobile_match.group(0).strip()
            if sender_mobile_match
            else body_mobile_matches[0]
        )
        header_type = "MOBILE_NUMBER"
        matched_header = mobile_display
        bank_sms_score = max(bank_sms_score, 88)
        red_flags.append(
            f"Bank/OTP alert sent from regular 10-digit mobile number ({mobile_display}) — official Indian banks only send alerts from 6-character TRAI DLT headers"
        )
        security_flags.append("10-Digit Mobile Fake Bank Sender")
    elif dlt_info is not None:
        matched_header = dlt_info["fullHeader"]
        matched_bank_name = dlt_info["bankName"]
        is_official_dlt = True
        if matched_bank_name:
            header_type = "OFFICIAL_DLT_BANK"
            security_flags.append(f"Official TRAI DLT Header ({matched_header} — {matched_bank_name})")
            bank_sms_score = 8
        else:
            header_type = "GENERIC_DLT"
            security_flags.append(f"TRAI DLT Header Format ({matched_header})")
            red_flags.append(
                f"SMS header '{matched_header}' matches 6-character TRAI DLT format but is not a recognized major bank code"
            )
            bank_sms_score = 45
    elif raw_sender:
        header_type = "UNKNOWN"
        matched_header = raw_sender[:32]
        red_flags.append(
            f"Unverified sender ID '{matched_header}' (does not match official XX-XXXXXX Indian bank TRAI DLT format)"
        )
        security_flags.append("Unverified Bank Sender Header")
        bank_sms_score = 68

    if body_has_personal_callback:
        bank_sms_score = max(bank_sms_score, 82)
        red_flags.append(
            "Message asks you to call a personal 10-digit mobile number for banking support"
        )
        security_flags.append("Personal Mobile Callback in Bank Alert")

    upi_trap_detected = bool(detected_traps)
    if upi_trap_detected:
        bank_sms_score = max(bank_sms_score, 92)
        for trap in detected_traps:
            red_flags.append(f"UPI / OTP Trap: {trap}")
        security_flags.append("UPI Collect / PIN Trap Detected")

    has_url = bool(re.search(r"https?://|www\.|\.[a-z]{2,4}/", text_lower))
    if has_url and any(w in text_lower for w in ("otp", "kyc", "cancel", "debit", "pin", "upi", "bank")):
        bank_sms_score = max(bank_sms_score, 82)
        red_flags.append("Suspicious external web link inside banking / OTP alert")
        security_flags.append("Phishing URL in Bank SMS")

    return {
        "senderInput": raw_sender,
        "headerType": header_type,
        "matchedHeader": matched_header,
        "matchedBankName": matched_bank_name,
        "isOfficialDltHeader": is_official_dlt,
        "isPersonalMobileNumber": is_personal_mobile,
        "upiCollectTrapDetected": upi_trap_detected,
        "upiTraps": detected_traps,
        "bankSmsScore": min(100, bank_sms_score),
        "redFlags": list(dict.fromkeys(red_flags)),
        "securityFlags": list(dict.fromkeys(security_flags)),
    }
