import json
import os
import pickle
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
import joblib
from groq import AsyncGroq, NotFoundError

from train_model import MODEL_PATH, train_and_save
from url_inspector import _analyze_url_flags, extract_urls_from_text, inspect_urls_in_text

JOBLIB_MODEL_PATH = Path(__file__).resolve().parent / "scam_model.joblib"


LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "kn": "Kannada (ಕನ್ನಡ)",
    "hi": "Hindi (हिन्दी)",
    "te": "Telugu (తెలుగు)",
}

VALID_CATEGORY_HINTS = (
    "digital_arrest",
    "cybercrime_attack",
    "spam_call",
    "bank_otp",
)

CATEGORY_FOCUS_GUIDANCE: Dict[str, str] = {
    "digital_arrest": (
        "Category Focus — DIGITAL ARREST SCAM: Focus on fake law-enforcement coercion "
        "(CBI/Police/ED/Narcotics/Customs/TRAI), courier-with-drugs fabrication, demand for secret "
        "Skype/WhatsApp video interrogation, psychological isolation, and fake arrest warrant/bail fund demands."
    ),
    "cybercrime_attack": (
        "Category Focus — CYBERCRIME ATTACK: Focus on phishing links, credential harvesting, "
        "account takeover/ransomware threats, malicious .apk sideloading, spoofed domains, and urgent technical repair lures."
    ),
    "spam_call": (
        "Category Focus — SPAM / FRAUD CALL: Focus on the caller phone number pattern, vishing call script, "
        "fake SIM/TRAI disconnection threats, fake courier or customer-care impersonation, and callback traps."
    ),
    "bank_otp": (
        "Category Focus — BANK ALERT / FAKE OTP SCAM: Focus on fake unauthorized-debit scares, "
        "UPI collect-request reversal tricks, KYC suspension phishing, and attempts to extract OTP, CVV, or UPI PIN."
    ),
}


def normalize_category_hint(category_hint: Optional[str]) -> Optional[str]:
    """Normalize supported threat category hints or return None."""
    cleaned = (category_hint or "").strip().lower().replace("-", "_")
    return cleaned if cleaned in VALID_CATEGORY_HINTS else None


def infer_category_hint(
    text: str,
    category: str = "",
    explicit_hint: Optional[str] = None,
) -> str:
    """Resolve explicit category hint or infer the closest government helpline reporting category."""
    normalized = normalize_category_hint(explicit_hint)
    if normalized:
        return normalized

    combined = f"{category or ''} {text or ''}".lower()
    if any(
        k in combined
        for k in (
            "digital arrest",
            "cbi",
            "narcotics",
            "customs",
            "money laundering",
            "arrest warrant",
            "skype",
            "video call",
            "courier has drugs",
            "fedex",
        )
    ):
        return "digital_arrest"
    if any(
        k in combined
        for k in (
            "otp",
            "upi",
            "collect request",
            "debit",
            "credit card",
            "cvv",
            "kyc",
            "rbi",
            "sbi",
            "hdfc",
            "icici",
            "axis bank",
            "bank account",
            "bank alert",
        )
    ):
        return "bank_otp"
    if any(
        k in combined
        for k in (
            "spam call",
            "fraud call",
            "caller number",
            "caller script",
            "trai",
            "sim block",
            "ivr",
            "telemarketer",
            "call our officer",
        )
    ):
        return "spam_call"
    return "cybercrime_attack"

# --- Layer 1: Psychological Bucket Regexes ---
BUCKET_PATTERNS: Dict[str, List[re.Pattern[str]]] = {
    "Urgency": [
        re.compile(r"\bwithin\s+\d+\s*(?:second|sec|secs|hour|hr|hrs|minute|min|mins|day|days)s?\b", re.I),
        re.compile(r"\bimmediately\b", re.I),
        re.compile(r"\bright\s+(?:now|away)\b", re.I),
        re.compile(r"\btonight\b", re.I),
        re.compile(r"\burgent(?:ly)?\b", re.I),
        re.compile(r"\blast\s+(?:warning|chance)\b", re.I),
        re.compile(r"\bfinal\s+notice\b", re.I),
        re.compile(r"\bexpir(?:e|es|ing)\s+(?:today|tonight|soon|in\s+\d+)\b", re.I),
        re.compile(r"\bbefore\s+(?:midnight|it['’]?s\s+too\s+late|it\s+is\s+too\s+late)\b", re.I),
        re.compile(r"\b(?:today|at)\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)\b", re.I),
        re.compile(r"\b(?:act|pay|transfer|send)\s+now\b", re.I),
        re.compile(r"\bor\s+else\b", re.I),
    ],
    "Fear/Authority": [
        re.compile(r"\bcbi\b", re.I),
        re.compile(r"\bwarrant\b", re.I),
        re.compile(r"\bdigital\s+arrest\b", re.I),
        re.compile(r"\belectricity\s+(?:power\s+|supply\s+)?(?:will\s+be\s+)?disconnect(?:ed|ion)?\b", re.I),
        re.compile(r"\b(?:power|meter|connection|supply)\s+(?:will\s+be\s+)?disconnect(?:ed|ion)?\b", re.I),
        re.compile(r"\bdisconnect(?:ed|ion)?\b", re.I),
        re.compile(r"\bpolice\b", re.I),
        re.compile(r"\bcyber\s*cell\b", re.I),
        re.compile(r"\bcustoms\b", re.I),
        re.compile(r"\bnarcotics\b", re.I),
        re.compile(r"\b(?:ed|enforcement\s+directorate)\b", re.I),
        re.compile(r"\btrai\b", re.I),
        re.compile(r"\brbi\b", re.I),
        re.compile(r"\bseized\b", re.I),
        re.compile(r"\barrest(?:ed)?\b", re.I),
        re.compile(r"\blegal\s+action\b", re.I),
        re.compile(r"\be-?challan\b", re.I),
        re.compile(r"\b(?:account|sim|card|number)\s+(?:will\s+be\s+)?(?:blocked|suspended|deactivated|frozen)\b", re.I),
        re.compile(r"\b(?:fir|criminal\s+case|money\s+laundering|supreme\s+court|high\s+court|court\s+order)\b", re.I),
        re.compile(r"\b(?:illegal\s+parcel|drugs?\s+(?:found|seized|parcel)|go\s+to\s+(?:jail|prison))\b", re.I),
        re.compile(r"\b(?:blackmail(?:ing|ed)?|extort(?:ion|ing)?|ransom)\b", re.I),
        re.compile(r"\b(?:kidnap(?:ped|ping)?|abduct(?:ed|ion)?)\b", re.I),
        re.compile(r"\b(?:kill|murder|hurt|harm|shoot|stab|attack|destroy|ruin)\s+(?:you|your\s+(?:family|life|son|daughter|wife|husband|parents|career))\b", re.I),
        re.compile(r"\b(?:going\s+to|gonna|will|i['’]?ll|we['’]?ll)\s+(?:kill|hurt|harm|shoot|attack|destroy|ruin|expose)\s+(?:you|your)\b", re.I),
        re.compile(r"\bleak\s+(?:your\s+)?(?:private\s+)?(?:photos?|videos?|pictures?|data|chats?)\b", re.I),
        re.compile(r"\b(?:come\s+to\s+your\s+(?:house|home)|know\s+where\s+you\s+live|family\s+is\s+in\s+danger)\b", re.I),
        re.compile(r"\b(?:face\s+(?:severe\s+)?consequences|you\s+will\s+regret|threaten(?:ing|ed)?)\b", re.I),
        re.compile(r"\bhack(?:ed|ing)?\s+(?:your\s+)?(?:phone|account|bank|device|camera)\b", re.I),
    ],
    "Secrecy": [
        re.compile(r"\bdon['’]?t\s+tell\s+(?:anyone|your\s+(?:family|parents|friends)|the\s+police|police)\b", re.I),
        re.compile(r"\bdo\s+not\s+tell\s+(?:anyone|your\s+(?:family|parents|friends)|the\s+police|police)\b", re.I),
        re.compile(r"\bdon['’]?t\s+(?:inform|call)(?:\s+anyone|\s+family|\s+the\s+police|\s+police)?\b", re.I),
        re.compile(r"\bdo\s+not\s+(?:inform|call)(?:\s+anyone|\s+family|\s+the\s+police|\s+police)?\b", re.I),
        re.compile(r"\bkeep\s+(?:this\s+)?(?:confidential|secret|private|quiet)\b", re.I),
        re.compile(r"\bstay\s*on\s+(?:the\s+)?video\s+call\b", re.I),
        re.compile(r"\bstay\s*on\s+(?:the\s+)?call\b", re.I),
        re.compile(r"\bdo\s+not\s+(?:disconnect|hang\s+up|leave\s+the\s+call)\b", re.I),
        re.compile(r"\bdon['’]?t\s+(?:disconnect|hang\s+up|leave\s+the\s+call)\b", re.I),
        re.compile(r"\bdon['’]?t\s+share\s+with\s+(?:family|anyone)\b", re.I),
        re.compile(r"\balone\s+in\s+(?:a\s+|the\s+)?room\b", re.I),
        re.compile(r"\bnobody\s+should\s+know\b", re.I),
    ],
}

# Severe direct threats (violence, kidnapping, blackmail, sextortion, coercive OTP/money theft)
# that must trigger HIGH_RISK immediately even as a single spoken sentence without URLs.
DIRECT_THREAT_PATTERNS: List[re.Pattern[str]] = [
    re.compile(r"\b(?:kill|murder|hurt|harm|shoot|stab|attack)\s+(?:you|your\s+(?:family|son|daughter|wife|husband|parents|child|kids?))\b", re.I),
    re.compile(r"\b(?:going\s+to|gonna|will|i['’]?ll|we['’]?ll)\s+(?:kill|hurt|harm|shoot|kidnap|destroy|ruin)\s+(?:you|your)\b", re.I),
    re.compile(r"\b(?:kidnap(?:ped|ping)?|abduct(?:ed|ion)?|ransom|blackmail(?:ing|ed)?|extort(?:ion|ing)?)\b", re.I),
    re.compile(r"\b(?:know\s+where\s+you\s+live|come\s+to\s+your\s+(?:house|home)|family\s+is\s+in\s+danger)\b", re.I),
    re.compile(r"\bleak\s+(?:your\s+)?(?:private\s+)?(?:photos?|videos?|pictures?|data|chats?)\b", re.I),
    re.compile(r"\b(?:bomb|explosive)\s+(?:threat|planted|at\s+your)\b", re.I),
    re.compile(r"\b(?:share|tell|give|send|read)\s+(?:me\s+)?(?:your\s+|the\s+)?(?:otp|upi\s*pin|cvv|atm\s*pin)\b", re.I),
    re.compile(r"\b(?:pay|transfer|send)\s+(?:me\s+)?(?:the\s+)?(?:money|amount|cash|rs\.?|₹|rupees|\d[\d,]*)\s+(?:or\s+(?:i|we|else)|otherwise|for\s+(?:bail|verification|release))\b", re.I),
]

# --- Layer 1: Suspicious URL Patterns ---
URL_REGEX = re.compile(r"https?://[^\s<>\"')]+", re.I)
APK_TOKEN_REGEX = re.compile(r"(?:https?://[^\s<>\"')]*\.apk\b|\b[\w.-]+\.apk\b)", re.I)
IPV4_HOST_REGEX = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")

SUSPICIOUS_TLDS = (".top", ".xyz", ".click", ".tk", ".ml", ".ga", ".cf", ".gq", ".info", ".buzz", ".club", ".vip")
URL_SHORTENERS = ("bit.ly", "tinyurl.com", "t.co", "rb.gy", "is.gd", "cutt.ly", "shorturl.at")

IMPERSONATED_BRANDS = (
    "bescom",
    "mescom",
    "bwssb",
    "sbi",
    "hdfc",
    "icici",
    "axis",
    "canara",
    "rbi",
    "parivahan",
    "echallan",
    "challan",
    "rto",
    "uidai",
    "aadhaar",
    "incometax",
    "trai",
    "police",
    "fedex",
    "fastag",
    "kyc",
)

OFFICIAL_ALLOWED_DOMAINS = (
    ".gov.in",
    ".nic.in",
    "bescom.co.in",
    "bescom.karnataka.gov.in",
    "sbi.co.in",
    "onlinesbi.sbi",
    "hdfcbank.com",
    "icicibank.com",
    "axisbank.com",
    "canarabank.com",
    "rbi.org.in",
    "fedex.com",
    "play.google.com",
)

_ML_MODEL_CACHE: Optional[Any] = None


def _get_ml_model() -> Tuple[Optional[Any], bool]:
    """Load the scikit-learn TF-IDF + LogisticRegression model (preferring scam_model.joblib)."""
    global _ML_MODEL_CACHE
    if _ML_MODEL_CACHE is not None:
        return _ML_MODEL_CACHE, True

    try:
        if JOBLIB_MODEL_PATH.exists():
            loaded = joblib.load(JOBLIB_MODEL_PATH)
            if isinstance(loaded, dict):
                if "pipeline" in loaded and loaded["pipeline"] is not None:
                    _ML_MODEL_CACHE = loaded["pipeline"]
                elif "vectorizer" in loaded and "model" in loaded:
                    from sklearn.pipeline import Pipeline

                    _ML_MODEL_CACHE = Pipeline(
                        [("tfidf", loaded["vectorizer"]), ("clf", loaded["model"])]
                    )
            else:
                _ML_MODEL_CACHE = loaded
            if _ML_MODEL_CACHE is not None:
                return _ML_MODEL_CACHE, True

        if not MODEL_PATH.exists():
            _ML_MODEL_CACHE = train_and_save(MODEL_PATH)
            return _ML_MODEL_CACHE, True

        with open(MODEL_PATH, "rb") as f:
            _ML_MODEL_CACHE = pickle.load(f)
        return _ML_MODEL_CACHE, True
    except Exception:
        return None, False


LEET_MAP = str.maketrans({"@": "a", "0": "o", "1": "i", "$": "s", "3": "e"})
_TOKEN_SPLIT_REGEX = re.compile(r"(\s+)")


def normalize_leetspeak(text: str) -> Tuple[str, bool]:
    """
    Normalize leetspeak obfuscation (@ -> a, 0 -> o, 1 -> i, $ -> s, 3 -> e)
    on word-like tokens while preserving pure numbers (e.g., '1 hour', '9:30'),
    URLs, and normal email addresses. Returns (normalized_text, was_modified).
    """
    if not text:
        return "", False

    changed = False
    out_parts: List[str] = []

    for part in _TOKEN_SPLIT_REGEX.split(text):
        if not part or part.isspace():
            out_parts.append(part)
            continue

        lower_part = part.lower()
        if lower_part.startswith(("http://", "https://")) or (
            "@" in part and "." in part.split("@", 1)[-1]
        ):
            out_parts.append(part)
            continue

        has_alpha = any(ch.isalpha() for ch in part)
        has_leet_char = any(ch in "@01$3" for ch in part)

        if has_alpha and has_leet_char:
            converted = part.translate(LEET_MAP)
            if converted != part:
                changed = True
            out_parts.append(converted)
        else:
            out_parts.append(part)

    return "".join(out_parts), changed


def analyze_rules(text: str) -> Dict[str, Any]:
    """Synchronous static Stage 2 check (no network redirects); use analyze_rules_async for full HEAD resolution."""
    normalized_text, leetspeak_detected = normalize_leetspeak(text)
    urls, binaries = extract_urls_from_text(text)
    static_inspections = [
        _analyze_url_flags(u, u, [u], {}, {"status": "unchecked", "malicious": False, "tags": []})
        for u in urls
    ] + [
        _analyze_url_flags(b, b, [b], {}, {"status": "skipped", "malicious": False, "tags": []})
        for b in binaries
    ]
    return _score_buckets_and_urls(
        text,
        static_inspections,
        normalized_text=normalized_text,
        leetspeak_detected=leetspeak_detected,
    )


def _score_buckets_and_urls(
    text: str,
    url_inspections: List[Dict[str, Any]],
    normalized_text: Optional[str] = None,
    leetspeak_detected: bool = False,
) -> Dict[str, Any]:
    """Score the 3 psychological manipulation buckets and aggregate URL red flags."""
    if normalized_text is None:
        normalized_text, leetspeak_detected = normalize_leetspeak(text)

    extracted_urls = [item["originalUrl"] for item in url_inspections]
    suspicious_urls: List[Dict[str, str]] = []
    for item in url_inspections:
        if item["redFlags"] or len(item["redirectChain"]) > 1:
            suspicious_urls.append(
                {
                    "url": item["originalUrl"],
                    "finalUrl": item["finalUrl"],
                    "chainSummary": item["chainSummary"],
                    "host": item["finalDomain"] or item["originalDomain"],
                    "reasons": ", ".join(item["redFlags"]) if item["redFlags"] else "Redirect observed",
                }
            )

    texts_to_check = [text] if normalized_text == text else [text, normalized_text]

    bucket_matches: Dict[str, List[str]] = {}
    for bucket_name, patterns in BUCKET_PATTERNS.items():
        found: List[str] = []
        seen_lower = set()
        for candidate in texts_to_check:
            for pattern in patterns:
                for m in pattern.finditer(candidate):
                    phrase = m.group(0).strip()
                    key = phrase.lower()
                    if phrase and key not in seen_lower:
                        seen_lower.add(key)
                        found.append(phrase)
        bucket_matches[bucket_name] = found

    direct_threats: List[str] = []
    seen_threats = set()
    for candidate in texts_to_check:
        for pattern in DIRECT_THREAT_PATTERNS:
            for m in pattern.finditer(candidate):
                phrase = m.group(0).strip()
                key = phrase.lower()
                if phrase and key not in seen_threats:
                    seen_threats.add(key)
                    direct_threats.append(phrase)
                    if key not in {x.lower() for x in bucket_matches["Fear/Authority"]}:
                        bucket_matches["Fear/Authority"].append(phrase)

    triggered_buckets = [name for name, items in bucket_matches.items() if items]
    bucket_count = len(triggered_buckets)
    rule_high_risk = bucket_count >= 2 or bool(direct_threats)

    rule_score = 0
    if bucket_count >= 3:
        rule_score += 80
    elif bucket_count == 2:
        rule_score += 68
    elif bucket_count == 1:
        rule_score += 32

    if direct_threats:
        rule_score = max(rule_score, min(96, 84 + 4 * (len(direct_threats) - 1)))

    if leetspeak_detected and bucket_count >= 1:
        rule_score += 10

    if suspicious_urls:
        rule_score += min(40, 22 + 10 * (len(suspicious_urls) - 1))
        severe_reasons = (
            "download",
            "Raw IP",
            "Redirect mismatch",
            "impersonation",
            "URLhaus",
            "Credential-masking",
            "Punycode",
        )
        if any(
            any(tok in item["reasons"] for tok in severe_reasons)
            for item in suspicious_urls
        ):
            rule_score += 15

    rule_score = min(100, rule_score)

    return {
        "triggeredBuckets": triggered_buckets,
        "bucketCount": bucket_count,
        "bucketMatches": bucket_matches,
        "extractedUrls": extracted_urls,
        "suspiciousUrls": suspicious_urls,
        "urlInspections": url_inspections,
        "leetspeakNormalized": leetspeak_detected,
        "ruleScore": rule_score,
        "ruleHighRisk": rule_high_risk,
    }


async def analyze_rules_async(
    text: str,
    http_client: Optional[httpx.AsyncClient] = None,
) -> Dict[str, Any]:
    """Stage 2: Normalize leetspeak, resolve URL redirect chains via HEAD + URLhaus, and score 3 buckets."""
    normalized_text, leetspeak_detected = normalize_leetspeak(text)
    url_inspections = await inspect_urls_in_text(text, http_client=http_client)
    return _score_buckets_and_urls(
        text,
        url_inspections,
        normalized_text=normalized_text,
        leetspeak_detected=leetspeak_detected,
    )


def predict_ml_scam_probability(text: str) -> Dict[str, Any]:
    """Stage 1: Load scam_model.joblib to get 0-100% probability and top weighted scam words (with leetspeak normalization)."""
    model, loaded = _get_ml_model()
    if not loaded or model is None:
        return {
            "scamProbability": 0.5,
            "mlScore": 50,
            "prediction": "UNKNOWN",
            "modelLoaded": False,
            "topScamWords": [],
            "topWeightedWords": [],
        }

    normalized_text, had_leet = normalize_leetspeak(text)
    candidates = [text, normalized_text] if had_leet and normalized_text != text else [text]
    probas = [float(model.predict_proba([c])[0][1]) for c in candidates]
    best_idx = 0 if len(probas) == 1 or probas[0] >= probas[1] else 1
    proba = probas[best_idx]
    best_text = candidates[best_idx]
    ml_score = int(round(max(0.0, min(1.0, proba)) * 100))

    top_weighted: List[Dict[str, Any]] = []
    try:
        vectorizer = model.named_steps.get("tfidf")
        clf = model.named_steps.get("clf")
        if vectorizer is not None and clf is not None:
            vec = vectorizer.transform([best_text])
            feature_names = vectorizer.get_feature_names_out()
            coefs = clf.coef_[0]
            _, col_indices = vec.nonzero()
            contributions: List[Tuple[str, float]] = []
            for idx in col_indices:
                weight = float(vec[0, idx] * coefs[idx])
                if weight > 0:
                    contributions.append((str(feature_names[idx]), weight))
            contributions.sort(key=lambda item: item[1], reverse=True)
            top_weighted = [
                {"word": word, "weight": round(weight, 4)}
                for word, weight in contributions[:6]
            ]
    except Exception:
        top_weighted = []

    return {
        "scamProbability": round(proba, 4),
        "mlScore": ml_score,
        "prediction": "SCAM" if proba >= 0.5 else "SAFE",
        "modelLoaded": True,
        "topScamWords": [item["word"] for item in top_weighted],
        "topWeightedWords": top_weighted,
    }


def _collect_rule_risky_words(rules: Dict[str, Any]) -> List[str]:
    words: List[str] = []
    seen = set()
    for matches in rules["bucketMatches"].values():
        for w in matches:
            if w.lower() not in seen:
                seen.add(w.lower())
                words.append(w)
    for url_info in rules["suspiciousUrls"]:
        u = url_info["url"]
        if u.lower() not in seen:
            seen.add(u.lower())
            words.append(u)
    return words


def _build_red_flags(rules: Dict[str, Any], ml: Dict[str, Any]) -> List[str]:
    flags: List[str] = []
    if rules["ruleHighRisk"]:
        flags.append(
            f"{rules['bucketCount']} Psychological Triggers: {', '.join(rules['triggeredBuckets'])}"
        )
    else:
        for bucket in rules["triggeredBuckets"]:
            sample = ", ".join(rules["bucketMatches"][bucket][:2])
            flags.append(f"{bucket} Cue ({sample})")

    for insp in rules.get("urlInspections", [])[:3]:
        if len(insp.get("redirectChain", [])) > 1:
            flags.append(f"Redirect Chain: {insp['chainSummary']}")
        for rf in insp.get("redFlags", [])[:2]:
            flags.append(f"{rf}: {insp['finalUrl']}")

    if not rules.get("urlInspections"):
        for url_info in rules["suspiciousUrls"][:3]:
            flags.append(f"Suspicious Link ({url_info['reasons']}): {url_info['url']}")

    if rules.get("leetspeakNormalized"):
        flags.append("Leetspeak obfuscation detected (e.g., @/0/1/$/3 substitution)")

    if ml["modelLoaded"] and ml["scamProbability"] >= 0.65:
        flags.append(f"ML Scam Classifier Score: {ml['mlScore']}% scam likelihood")

    return list(dict.fromkeys(flags))[:8]


def collect_security_flags(
    rules: Dict[str, Any],
    extra_flags: Optional[List[str]] = None,
) -> List[str]:
    """Build deduplicated list of evasion tricks caught across URL, OCR/QR, and text layers."""
    sec_flags: List[str] = []
    if rules.get("leetspeakNormalized"):
        sec_flags.append("Leetspeak obfuscation")
    for insp in rules.get("urlInspections", []):
        for sf in insp.get("securityFlags", []):
            if sf not in sec_flags:
                sec_flags.append(sf)
    for ef in extra_flags or []:
        if ef and ef not in sec_flags:
            sec_flags.append(ef)
    return sec_flags


def _fallback_explanation(
    risk_level: str,
    rules: Dict[str, Any],
    language: str,
    category_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Localized 2-sentence fallback explanation and safety advice when Groq is unavailable."""
    hint = normalize_category_hint(category_hint)
    if risk_level != "SAFE" and hint == "digital_arrest":
        digital_templates = {
            "en": {
                "category": "Suspected Digital Arrest Scam",
                "explanation": (
                    "This matches the Digital Arrest extortion pattern where scammers impersonate CBI, Police, Customs, or Narcotics officers claiming a parcel or Aadhaar link to drugs. "
                    "Indian law enforcement never conducts arrests or bail hearings over Skype or WhatsApp video calls—hang up immediately and do not pay."
                ),
                "actions": [
                    "Disconnect the call right away and never transfer 'verification' or 'bail' funds.",
                    "Call National Cyber Helpline 1930 immediately and report at cybercrime.gov.in.",
                ],
            },
            "kn": {
                "category": "ಶಂಕಿತ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆ",
                "explanation": (
                    "ಇದು ನಕಲಿ CBI, ಪೊಲೀಸ್ ಅಥವಾ ಕಸ್ಟಮ್ಸ್ ಅಧಿಕಾರಿಗಳ ಹೆಸರಿನಲ್ಲಿ ಪಾರ್ಸೆಲ್ ಅಥವಾ ಡ್ರಗ್ಸ್ ಪ್ರಕರಣದ ಭಯ ಹುಟ್ಟಿಸುವ ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ ವಂಚನೆಯಾಗಿದೆ. "
                    "ನಿಜವಾದ ಪೊಲೀಸರು ಎಂದಿಗೂ ವೀಡಿಯೊ ಕರೆಯಲ್ಲಿ ಬಂಧನ ಅಥವಾ ಹಣದ ಬೇಡಿಕೆ ಇಡುವುದಿಲ್ಲ—ತಕ್ಷಣ ಕರೆ ಕಡಿತಗೊಳಿಸಿ."
                ),
                "actions": [
                    "ತಕ್ಷಣ ಕರೆ ನಿಲ್ಲಿಸಿ ಮತ್ತು ಯಾವುದೇ 'ವೆರಿಫಿಕೇಶನ್' ಹಣವನ್ನು ಕಳುಹಿಸಬೇಡಿ.",
                    "ತಕ್ಷಣ 1930 ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ ಮತ್ತು cybercrime.gov.in ನಲ್ಲಿ ದೂರು ನೀಡಿ.",
                ],
            },
            "hi": {
                "category": "संदिग्ध डिजिटल अरेस्ट घोटाला",
                "explanation": (
                    "यह नकली CBI, पुलिस या कस्टम्स अधिकारी बनकर पार्सल या ड्रग्स केस का डर दिखाने वाला डिजिटल अरेस्ट घोटाला है। "
                    "असली पुलिस या जांच एजेंसी कभी भी वीडियो कॉल पर गिरफ्तारी या पैसे की मांग नहीं करती—तुरंत कॉल काट दें।"
                ),
                "actions": [
                    "तुरंत कॉल काटें और किसी भी खाते में 'वेरिफिकेशन' पैसा न भेजें।",
                    "तुरंत 1930 पर कॉल करें और cybercrime.gov.in पर शिकायत दर्ज करें।",
                ],
            },
            "te": {
                "category": "అనుమానాస్పద డిజిటల్ అరెస్ట్ మోసం",
                "explanation": (
                    "ఇది నకిలీ CBI, పోలీస్ లేదా కస్టమ్స్ అధికారుల పేరుతో పార్శిల్ లేదా డ్రగ్స్ కేసు పేరు చెప్పి భయపెట్టే డిజిటల్ అరెస్ట్ మోసం. "
                    "నిజమైన పోలీసులు ఎప్పుడూ వీడియో కాల్‌లో అరెస్ట్ లేదా డబ్బు అడగరు—వెంటనే కాల్ కట్ చేయండి."
                ),
                "actions": [
                    "వెంటనే కాల్ ఆపి, ఎలాంటి 'వెరిఫికేషన్' డబ్బులు పంపకండి.",
                    "తక్షణమే 1930 కు కాల్ చేసి cybercrime.gov.in లో ఫిర్యాదు చేయండి.",
                ],
            },
        }
        return digital_templates.get(language) or digital_templates["en"]

    if risk_level != "SAFE" and hint == "bank_otp":
        bank_templates = {
            "en": {
                "category": "Fraudulent Bank Alert / Fake OTP Trap",
                "explanation": (
                    "Scammers send fake unauthorized-debit alerts or UPI collect requests claiming you must share an OTP or approve a PIN to cancel a transaction. "
                    "Entering a UPI PIN or sharing an OTP always authorizes money leaving your account, never a refund or cancellation."
                ),
                "actions": [
                    "Never share any OTP or enter your UPI PIN on collect requests.",
                    "If money was debited, call 1930 and RBI Helpline 14448 immediately to freeze funds.",
                ],
            },
            "kn": {
                "category": "ನಕಲಿ ಬ್ಯಾಂಕ್ ಎಚ್ಚರಿಕೆ / OTP ವಂಚನೆ",
                "explanation": (
                    "ಹಣ ಕಡಿತವನ್ನು ರದ್ದುಗೊಳಿಸಲು OTP ಹಂಚಿಕೊಳ್ಳಿ ಅಥವಾ UPI ಪಿನ್ ನಮೂದಿಸಿ ಎಂದು ವಂಚಕರು ನಕಲಿ ಬ್ಯಾಂಕ್ ಎಚ್ಚರಿಕೆ ಕಳುಹಿಸುತ್ತಾರೆ. "
                    "OTP ಅಥವಾ UPI PIN ನೀಡಿದರೆ ನಿಮ್ಮ ಖಾತೆಯಿಂದ ಹಣ ಕಡಿತವಾಗುತ್ತದೆ ಹೊರತು ಮರುಪಾವತಿ ಬರುವುದಿಲ್ಲ."
                ),
                "actions": [
                    "ಯಾವುದೇ ಕಾರಣಕ್ಕೂ OTP ಹಂಚಿಕೊಳ್ಳಬೇಡಿ ಅಥವಾ UPI PIN ನಮೂದಿಸಬೇಡಿ.",
                    "ಹಣ ಕಡಿತವಾಗಿದ್ದರೆ ತಕ್ಷಣ 1930 ಮತ್ತು RBI ಸಹಾಯವಾಣಿ 14448 ಗೆ ಕರೆ ಮಾಡಿ.",
                ],
            },
            "hi": {
                "category": "नकली बैंक अलर्ट / फर्जी OTP जाल",
                "explanation": (
                    "ठग लेनदेन रद्द करने के बहाने OTP पूछने या UPI collect request मंजूर कराने के लिए नकली बैंक अलर्ट भेजते हैं। "
                    "OTP बताने या UPI PIN डालने से पैसा हमेशा आपके खाते से कटता है, कभी वापस नहीं आता।"
                ),
                "actions": [
                    "किसी भी व्यक्ति को OTP न बताएं और नकली UPI अनुरोध अस्वीकार करें।",
                    "पैसे कटने पर तुरंत 1930 और RBI हेल्पलाइन 14448 पर कॉल करें।",
                ],
            },
            "te": {
                "category": "నకిలీ బ్యాంక్ అలర్ట్ / ఫేక్ OTP మోసం",
                "explanation": (
                    "డెబిట్ రద్దు చేయాలనే నెపంతో OTP చెప్పమని లేదా UPI పిన్ ఎంటర్ చేయమని మోసగాళ్లు నకిలీ బ్యాంక్ అలర్ట్‌లు పంపుతారు. "
                    "OTP లేదా UPI PIN ఇవ్వడం వల్ల డబ్బు మీ ఖాతా నుండి పోతుంది తప్ప రీఫండ్ రాదు."
                ),
                "actions": [
                    "ఎవరికీ OTP చెప్పకండి మరియు UPI కలెక్ట్ రిక్వెస్ట్‌లను ఆమోదించకండి.",
                    "డబ్బు కట్ అయితే వెంటనే 1930 మరియు RBI హెల్ప్‌లైన్ 14448 కు కాల్ చేయండి.",
                ],
            },
        }
        return bank_templates.get(language) or bank_templates["en"]

    if risk_level != "SAFE" and hint == "spam_call":
        spam_templates = {
            "en": {
                "category": "Suspected Spam / Fraud Vishing Call",
                "explanation": (
                    "Unsolicited callers threatening SIM deactivation, TRAI disconnection, courier seizure, or instant KYC suspension use scripted fear to trick victims. "
                    "Legitimate telecom operators and government departments never force callers to dial code prefixes or pay over personal calls."
                ),
                "actions": [
                    "Hang up, block the caller number, and do not press IVR digits or dial USSD codes.",
                    "Report the fraud caller on DoT Sanchar Saathi Chakshu (sancharsaathi.gov.in/sfc).",
                ],
            },
            "kn": {
                "category": "ಶಂಕಿತ ಸ್ಪ್ಯಾಮ್ / ವಂಚನೆ ಕರೆ",
                "explanation": (
                    "SIM ಕಾರ್ಡ್ ಬ್ಲಾಕ್, TRAI ಕಡಿತ ಅಥವಾ ನಕಲಿ ಕೊರಿಯರ್ ನೆಪ ಹೇಳಿ ಭಯ ಹುಟ್ಟಿಸುವ ಅಪರಿಚಿತ ಕರೆಗಳು ವಂಚನೆಯ ತಂತ್ರಗಳಾಗಿವೆ. "
                    "ಅಧಿಕೃತ ಟೆಲಿಕಾಂ ಸಂಸ್ಥೆಗಳು ಅಥವಾ ಸರ್ಕಾರಿ ಕಚೇರಿಗಳು ಕರೆ ಮೂಲಕ ಹಣ ಅಥವಾ ವೈಯಕ್ತಿಕ ವಿವರ ಕೇಳುವುದಿಲ್ಲ."
                ),
                "actions": [
                    "ಕರೆ ನಿಲ್ಲಿಸಿ, ನಂಬರ್ ಬ್ಲಾಕ್ ಮಾಡಿ ಮತ್ತು ಯಾವುದೇ OTP ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
                    "DoT ಸಂಚಾರ್ ಸಾಥಿ ಚಕ್ಷು (sancharsaathi.gov.in/sfc) ನಲ್ಲಿ ಈ ನಂಬರ್ ವರದಿ ಮಾಡಿ.",
                ],
            },
            "hi": {
                "category": "संदिग्ध स्पैम / फ्रॉड कॉल",
                "explanation": (
                    "सिम बंद होने, TRAI कार्रवाई या नकली पार्सल की धमकी देकर डराने वाली अनजान कॉल ठगी की स्क्रिप्ट होती हैं। "
                    "असली टेलीकॉम कंपनियां या सरकारी विभाग फोन कॉल पर पैसे या गोपनीय कोड नहीं मांगते।"
                ),
                "actions": [
                    "कॉल काटकर नंबर ब्लॉक करें और किसी भी कोड या लिंक पर भरोसा न करें।",
                    "फर्जी कॉल नंबर की रिपोर्ट DoT संचार साथी चक्षु (sancharsaathi.gov.in/sfc) पर करें।",
                ],
            },
            "te": {
                "category": "అనుమానాస్పద స్పామ్ / ఫ్రాడ్ కాల్",
                "explanation": (
                    "SIM బ్లాక్, TRAI కనెక్షన్ కట్ లేదా నకిలీ కొరియర్ పేరుతో భయపెట్టే అపరిచిత కాల్స్ మోసపూరిత స్క్రిప్ట్‌లు. "
                    "అసలైన టెలికాం సంస్థలు లేదా ప్రభుత్వ విభాగాలు ఫోన్ కాల్‌లో డబ్బు లేదా వ్యక్తిగత వివరాలు అడగవు."
                ),
                "actions": [
                    "కాల్ కట్ చేసి ఆ నంబర్‌ను బ్లాక్ చేయండి మరియు ఎటువంటి కోడ్‌లు నొక్కకండి.",
                    "DoT సంచార్ సాథీ చక్షు (sancharsaathi.gov.in/sfc) లో ఆ నంబర్‌ను రిపోర్ట్ చేయండి.",
                ],
            },
        }
        return spam_templates.get(language) or spam_templates["en"]

    if risk_level == "HIGH_RISK":
        templates = {
            "en": {
                "category": "High-Risk Multi-Signal Scam Alert",
                "explanation": (
                    "This message combines high-pressure scam tactics such as fake authority threats, urgency, or suspicious links designed to steal money or OTPs. "
                    "Legitimate Indian banks, utilities, and government agencies never demand immediate payments or secret video calls through unverified links."
                ),
                "actions": [
                    "Do NOT click any links, install .apk files, or share OTPs/UPI PIN.",
                    "Verify independently on official .gov.in portals or call 1930 immediately.",
                ],
            },
            "kn": {
                "category": "ಹೆಚ್ಚಿನ ಅಪಾಯದ ವಂಚನೆ ಎಚ್ಚರಿಕೆ",
                "explanation": (
                    "ಈ ಸಂದೇಶವು ಹಣ ಅಥವಾ OTP ಕದಿಯಲು ನಕಲಿ ಅಧಿಕಾರದ ಬೆದರಿಕೆ, ತುರ್ತು ಒತ್ತಡ ಅಥವಾ ಅನುಮಾನಾಸ್ಪದ ಲಿಂಕ್‌ಗಳನ್ನು ಬಳಸುತ್ತದೆ. "
                    "ಅಧಿಕೃತ ಬ್ಯಾಂಕ್‌ಗಳು, ಬೆಸ್ಕಾಂ ಅಥವಾ ಸರ್ಕಾರಿ ಇಲಾಖೆಗಳು ಎಂದಿಗೂ ಅಪರಿಚಿತ ಲಿಂಕ್ ಮೂಲಕ ತಕ್ಷಣದ ಪಾವತಿ ಅಥವಾ ರಹಸ್ಯ ವೀಡಿಯೊ ಕರೆ ಕೇಳುವುದಿಲ್ಲ."
                ),
                "actions": [
                    "ಯಾವುದೇ ಲಿಂಕ್ ಕ್ಲಿಕ್ ಮಾಡಬೇಡಿ, .apk ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಬೇಡಿ ಮತ್ತು OTP ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
                    "ಅಧಿಕೃತ ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ ಅಥವಾ ತಕ್ಷಣ 1930 ಸಹಾಯವಾಣಿಗೆ ಕರೆ ಮಾಡಿ.",
                ],
                "redFlags": [
                    "ತುರ್ತು ಒತ್ತಡ ಮತ್ತು ಭಯ ಹುಟ್ಟಿಸುವ ತಂತ್ರಗಳು ಪತ್ತೆಯಾಗಿವೆ",
                    "ಅನುಮಾನಾಸ್ಪದ ಅಥವಾ ನಕಲಿ ಲಿಂಕ್ / ಡೊಮೇನ್ ಕಂಡುಬಂದಿದೆ",
                    "ವಂಚನೆ ಮಾದರಿಯ ಪದಗಳ ಬಳಕೆ ಕಂಡುಬಂದಿದೆ",
                ],
            },
            "hi": {
                "category": "उच्च जोखिम घोटाला चेतावनी",
                "explanation": (
                    "इस संदेश में पैसे या OTP चुराने के लिए नकली सरकारी/बैंक धमकी, जल्दबाजी का दबाव या संदिग्ध लिंक का उपयोग किया गया है। "
                    "असली बैंक, बिजली बोर्ड या पुलिस कभी भी अनजान लिंक से तुरंत भुगतान करने या गुप्त वीडियो कॉल पर बने रहने को नहीं कहते।"
                ),
                "actions": [
                    "किसी भी संदिग्ध लिंक पर क्लिक न करें, .apk फाइल इंस्टॉल न करें और OTP/UPI PIN साझा न करें।",
                    "आधिकारिक .gov.in वेबसाइट पर जांच करें या तुरंत साइबर हेल्पलाइन 1930 पर कॉल करें।",
                ],
                "redFlags": [
                    "जल्दबाजी और डर दिखाने वाले संकेत मिले हैं",
                    "संदिग्ध या नकली लिंक/डोमेन पाया गया है",
                ],
            },
            "te": {
                "category": "అధిక ప్రమాద స్కామ్ హెచ్చరిక",
                "explanation": (
                    "ఈ సందేశం డబ్బు లేదా OTP దొంగిలించడానికి నకిలీ అధికారుల బెదిరింపులు, అత్యవసర ఒత్తిడి లేదా అనుమానాస్పద లింక్‌లను ఉపయోగిస్తోంది. "
                    "నిజమైన బ్యాంకులు లేదా ప్రభుత్వ సంస్థలు ఎప్పుడూ తెలియని లింక్‌ల ద్వారా తక్షణ చెల్లింపులు లేదా రహస్య వీడియో కాల్స్ అడగవు."
                ),
                "actions": [
                    "ఏ లింక్‌ను క్లిక్ చేయవద్దు, .apk ఫైల్ ఇన్‌స్టాల్ చేయవద్దు మరియు OTP/UPI PIN పంచవద్దు.",
                    "అధికారిక వెబ్‌సైట్‌లో తనిఖీ చేయండి లేదా వెంటనే 1930 హెల్ప్‌లైన్‌కు కాల్ చేయండి.",
                ],
                "redFlags": [
                    "అత్యవసర ఒత్తిడి మరియు భయపెట్టే సంకేతాలు గుర్తించబడ్డాయి",
                    "అనుమానాస్పద లేదా నకిలీ లింక్ కనుగొనబడింది",
                ],
            },
        }
    elif risk_level == "CAUTION":
        templates = {
            "en": {
                "category": "Suspicious Message Requiring Verification",
                "explanation": (
                    "This message contains warning cues such as an unverified link or urgent phrasing that resembles common phishing attempts. "
                    "Avoid interacting with embedded links or phone numbers until you confirm the sender independently."
                ),
                "actions": [
                    "Check the request directly inside the official app or website.",
                    "Never enter your UPI PIN, card CVV, or Aadhaar on unverified pages.",
                ],
            },
            "kn": {
                "category": "ಪರಿಶೀಲನೆ ಅಗತ್ಯವಿರುವ ಅನುಮಾನಾಸ್ಪದ ಸಂದೇಶ",
                "explanation": (
                    "ಈ ಸಂದೇಶದಲ್ಲಿ ಪರಿಶೀಲಿಸದ ಲಿಂಕ್ ಅಥವಾ ತುರ್ತು ಪದಗಳಂತಹ ಎಚ್ಚರಿಕೆ ಚಿಹ್ನೆಗಳಿವೆ, ಇದು ಫಿಶಿಂಗ್ ಪ್ರಯತ್ನದಂತೆ ಕಾಣುತ್ತದೆ. "
                    "ಕಳುಹಿಸಿದವರನ್ನು ಸ್ವತಂತ್ರವಾಗಿ ದೃಢೀಕರಿಸುವವರೆಗೆ ಯಾವುದೇ ಲಿಂಕ್ ಅಥವಾ ಫೋನ್ ಸಂಖ್ಯೆಯನ್ನು ಬಳಸಬೇಡಿ."
                ),
                "actions": [
                    "ಅಧಿಕೃತ ಆ್ಯಪ್ ಅಥವಾ ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
                    "ಪರಿಶೀಲಿಸದ ಪುಟಗಳಲ್ಲಿ UPI PIN, CVV ಅಥವಾ ಆಧಾರ್ ವಿವರಗಳನ್ನು ನಮೂದಿಸಬೇಡಿ.",
                ],
            },
            "hi": {
                "category": "संदिग्ध संदेश - सत्यापन आवश्यक",
                "explanation": (
                    "इस संदेश में असत्यापित लिंक या जल्दबाजी जैसे चेतावनी संकेत हैं, जो सामान्य फ़िशिंग प्रयास से मिलते हैं। "
                    "प्रेषक की स्वतंत्र पुष्टि किए बिना किसी भी लिंक या फोन नंबर पर भरोसा न करें।"
                ),
                "actions": [
                    "अनुरोध की जांच सीधे आधिकारिक ऐप या वेबसाइट पर करें।",
                    "असत्यापित पेज पर कभी भी UPI PIN, CVV या आधार विवरण न डालें।",
                ],
            },
            "te": {
                "category": "ధృవీకరణ అవసరమైన అనుమానాస్పద సందేశం",
                "explanation": (
                    "ఈ సందేశంలో ధృవీకరించని లింక్ లేదా అత్యవసర పదాలు వంటి హెచ్చరిక సంకేతాలు ఉన్నాయి, ఇవి ఫిషింగ్ ప్రయత్నంలా కనిపిస్తున్నాయి. "
                    "పంపినవారిని స్వతంత్రంగా నిర్ధారించుకునే వరకు లింక్‌లు లేదా నంబర్‌లను సంప్రదించవద్దు."
                ),
                "actions": [
                    "అధికారిక యాప్ లేదా వెబ్‌సైట్‌లో నేరుగా అభ్యర్థనను తనిఖీ చేయండి.",
                    "ధృవీకరించని పేజీలలో ఎప్పుడూ UPI PIN, CVV లేదా ఆధార్ వివరాలు నమోదు చేయవద్దు.",
                ],
            },
        }
    else:
        templates = {
            "en": {
                "category": "Safe / Normal Communication",
                "explanation": (
                    "No suspicious URLs, coercive urgency, fear, or secrecy scam patterns were detected in this message. "
                    "It appears to be normal communication, though you should always double-check payment recipients before confirming UPI transfers."
                ),
                "actions": [
                    "Verify the recipient name inside your UPI app before approving any payment.",
                ],
            },
            "kn": {
                "category": "ಸುರಕ್ಷಿತ / ಸಾಮಾನ್ಯ ಸಂದೇಶ",
                "explanation": (
                    "ಈ ಸಂದೇಶದಲ್ಲಿ ಅನುಮಾನಾಸ್ಪದ URL, ಭಯ ಅಥವಾ ತುರ್ತು ಒತ್ತಡದ ವಂಚನೆ ಲಕ್ಷಣಗಳು ಕಂಡುಬಂದಿಲ್ಲ. "
                    "ಇದು ಸಾಮಾನ್ಯ ಸಂದೇಶದಂತೆ ಕಾಣುತ್ತದೆ, ಆದರೂ UPI ಪಾವತಿ ಮಾಡುವ ಮೊದಲು ಸ್ವೀಕರಿಸುವವರ ಹೆಸರನ್ನು ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ."
                ),
                "actions": [
                    "ಯಾವುದೇ ಪಾವತಿಗೆ ಅನುಮೋದನೆ ನೀಡುವ ಮೊದಲು ನಿಮ್ಮ UPI ಆ್ಯಪ್‌ನಲ್ಲಿ ಸ್ವೀಕರಿಸುವವರ ಹೆಸರನ್ನು ಪರಿಶೀಲಿಸಿ.",
                ],
            },
            "hi": {
                "category": "सुरक्षित / सामान्य संदेश",
                "explanation": (
                    "इस संदेश में कोई संदिग्ध लिंक, डर या जल्दबाजी वाला घोटाला पैटर्न नहीं मिला है। "
                    "यह सामान्य संदेश प्रतीत होता है, फिर भी किसी भी UPI भुगतान की पुष्टि करने से पहले प्राप्तकर्ता का नाम जांच लें।"
                ),
                "actions": [
                    "कोई भी भुगतान मंजूर करने से पहले अपने UPI ऐप में प्राप्तकर्ता का नाम अवश्य जांचें।",
                ],
            },
            "te": {
                "category": "సురక్షితమైన / సాధారణ సందేశం",
                "explanation": (
                    "ఈ సందేశంలో అనుమానాస్పద లింక్‌లు, భయం లేదా అత్యవసర మోసపూరిత సంకేతాలు ఏవీ కనుగొనబడలేదు. "
                    "ఇది సాధారణ సందేశంగా కనిపిస్తోంది, అయినప్పటికీ UPI చెల్లింపును నిర్ధారించే ముందు గ్రహీత పేరును తనిఖీ చేసుకోండి."
                ),
                "actions": [
                    "ఏదైనా చెల్లింపును ఆమోదించే ముందు మీ UPI యాప్‌లో గ్రహీత పేరును సరిచూసుకోండి.",
                ],
            },
        }

    chosen = templates.get(language) or templates["en"]
    return chosen


async def explain_with_groq(
    text: str,
    risk_level: str,
    score: int,
    red_flags: List[str],
    rules: Dict[str, Any],
    ml: Dict[str, Any],
    language: str = "en",
    category_hint: Optional[str] = None,
    source_kind: str = "text",
) -> Tuple[Dict[str, Any], bool, str]:
    """Stage 3: Call Groq LLM for independent semantic threat scoring, 2-sentence explanation, safety advice, and exact risky words."""
    configured_model = os.getenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return _fallback_explanation(risk_level, rules, language, category_hint), False, configured_model

    lang_label = LANGUAGE_NAMES.get(language, "English")
    candidate_models = list(
        dict.fromkeys(
            [
                configured_model,
                "llama-3.3-70b-versatile",
                "openai/gpt-oss-120b",
                "openai/gpt-oss-20b",
            ]
        )
    )

    url_summary_for_ai = [
        {
            "originalUrl": item["originalUrl"],
            "finalUrl": item["finalUrl"],
            "redirectChain": item["chainSummary"],
            "redFlags": item["redFlags"],
            "urlhausStatus": item["urlhausStatus"],
        }
        for item in rules.get("urlInspections", [])
    ]

    normalized_hint = normalize_category_hint(category_hint)
    focus_line = (
        f"{CATEGORY_FOCUS_GUIDANCE[normalized_hint]}\n"
        if normalized_hint and normalized_hint in CATEGORY_FOCUS_GUIDANCE
        else ""
    )
    source_note = (
        "Input type: SPOKEN VOICE / AUDIO TRANSCRIPT (may be conversational, noisy, or multilingual/code-switched).\n"
        if source_kind == "audio"
        else f"Input type: {source_kind.upper()} submission.\n"
    )

    prompt = (
        f"Target output language: {lang_label}\n"
        f"{source_note}"
        f"{focus_line}"
        f"Preliminary heuristic/ML riskLevel: {risk_level} (score: {score}/100)\n"
        f"Stage 1 SMS-trained ML score: {ml['mlScore']}% (scam probability: {ml['scamProbability']:.2%}, "
        f"top weighted scam words: {ml.get('topScamWords', [])})\n"
        f"Stage 2 triggered psychological buckets: {rules['triggeredBuckets']}\n"
        f"Stage 2 URL redirect chains & destination inspections: {url_summary_for_ai or rules['suspiciousUrls']}\n"
        f"Detected red flags: {red_flags}\n\n"
        f"Original message/transcript:\n{text}\n\n"
        "IMPORTANT SCORING INSTRUCTIONS:\n"
        "- Stage 1 ML is trained primarily on English SMS spam and often UNDER-SCORES spoken threats, physical/violence threats, "
        "blackmail, extortion, kidnapping/ransom, harassment, digital arrest phone scripts, OTP/UPI coercion, and Hindi/Kannada/Telugu/Hinglish transcripts.\n"
        "- Independently evaluate the TRUE semantic danger of the message/transcript and set aiRiskScore (integer 0-100):\n"
        "  * 78-100 (HIGH_RISK): Any direct or implied threat of violence/harm/kidnapping/stalking, blackmail/extortion/sextortion/ransom, "
        "fake Police/CBI/ED/Customs/Court/Digital Arrest coercion, OTP/UPI PIN/bank theft, or coercive demand for money or personal info.\n"
        "  * 40-69 (CAUTION): Suspicious unsolicited pressure, mild intimidation, unverified links/offers, or questionable requests.\n"
        "  * 0-30 (SAFE): Clearly benign everyday conversation with no threat, coercion, harassment, or scam intent.\n"
        "- Base category, explanation, redFlags, and recommendedActions on YOUR true assessment (do not blindly repeat a low Stage 1 score if the text is a threat or scam).\n\n"
        "Return ONLY valid JSON with these exact keys (write ALL user-facing text strictly in the requested Target output language script):\n"
        "{\n"
        '  "aiRiskScore": <integer 0-100>,\n'
        '  "category": "<3-7 word category title strictly in target language>",\n'
        '  "explanation": "<EXACTLY 2 clear sentences in plain language strictly in the target language explaining both psychological manipulation/threat and technical risk signals; if a shortener/redirect was found, explicitly state where it leads>",\n'
        '  "recommendedActions": ["<safety step 1 strictly in target language>", "<safety step 2 strictly in target language>"],\n'
        '  "redFlags": ["<concise translated red flag strictly in target language matching detected red flags>"],\n'
        '  "riskyWords": ["<exact substring from original message>", "..."]\n'
        "}\n"
        "For riskyWords: copy ONLY exact words or short phrases that literally appear in the original message (empty list if SAFE)."
    )

    try:
        async with AsyncGroq(api_key=api_key, timeout=22.0) as client:
            for model_name in candidate_models:
                try:
                    completion = await client.chat.completions.create(
                        model=model_name,
                        temperature=0.1,
                        max_tokens=2500,
                        response_format={"type": "json_object"},
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are KavachAI, an Indian cybersecurity assistant. "
                                    "Write concise 2-sentence plain-language explanations and actionable safety advice strictly in the requested language."
                                ),
                            },
                            {"role": "user", "content": prompt},
                        ],
                    )
                    content = (completion.choices[0].message.content or "").strip()
                    if not content:
                        continue
                    raw = json.loads(content)
                    if not str(raw.get("explanation") or "").strip():
                        continue
                    return raw, True, model_name
                except (NotFoundError, json.JSONDecodeError, Exception):
                    continue
        return _fallback_explanation(risk_level, rules, language, category_hint), False, configured_model
    except Exception:
        return _fallback_explanation(risk_level, rules, language, category_hint), False, configured_model


async def finalize_scan_text_report(
    text: str,
    ml: Dict[str, Any],
    rules: Dict[str, Any],
    language: str = "en",
    extra_security_flags: Optional[List[str]] = None,
    category_hint: Optional[str] = None,
    source_kind: str = "text",
) -> Dict[str, Any]:
    """Combine Stage 1 (ML) + Stage 2 (Heuristics/URLs) and Stage 3 (Groq semantic scoring & explanation)."""
    cleaned_text = (text or "").strip()
    lang = (language or "en").strip().lower()
    if lang not in LANGUAGE_NAMES:
        lang = "en"

    rule_score = rules["ruleScore"]
    ml_score = ml["mlScore"]

    if rules["ruleHighRisk"]:
        # 2+ psychological buckets or direct severe threat triggered -> flag HIGH_RISK
        combined_score = max(78, rule_score, round(0.6 * rule_score + 0.4 * ml_score))
        risk_level = "HIGH_RISK"
    elif rules["suspiciousUrls"] and (
        ml_score >= 55
        or rules["bucketCount"] >= 1
        or any(
            ".apk" in u["url"].lower() or "IP address" in u["reasons"]
            for u in rules["suspiciousUrls"]
        )
    ):
        combined_score = max(74, round(0.55 * rule_score + 0.45 * ml_score))
        risk_level = "HIGH_RISK"
    else:
        if rules["bucketCount"] == 0 and not rules["suspiciousUrls"]:
            combined_score = ml_score
        else:
            combined_score = round(0.55 * rule_score + 0.45 * ml_score)

        combined_score = max(0, min(100, combined_score))
        if combined_score >= 70:
            risk_level = "HIGH_RISK"
        elif combined_score >= 38:
            risk_level = "CAUTION"
        else:
            risk_level = "SAFE"

    red_flags = _build_red_flags(rules, ml)
    security_flags = collect_security_flags(rules, extra_flags=extra_security_flags)
    rule_risky_words = _collect_rule_risky_words(rules)

    # Stage 3: Groq AI independent semantic threat assessment, plain-language warning & risky words
    ai_output, used_groq, used_model = await explain_with_groq(
        text=cleaned_text,
        risk_level=risk_level,
        score=combined_score,
        red_flags=red_flags,
        rules=rules,
        ml=ml,
        language=lang,
        category_hint=category_hint,
        source_kind=source_kind,
    )

    # Allow Groq's semantic score to elevate under-scored threats (especially voice/audio
    # transcripts, verbal/physical threats, extortion, and multilingual speech where SMS ML under-scores),
    # while never downgrading deterministic rule/URL HIGH_RISK detections.
    if used_groq and ai_output.get("aiRiskScore") is not None:
        try:
            ai_risk_score = max(0, min(100, int(round(float(ai_output["aiRiskScore"])))))
        except (TypeError, ValueError):
            ai_risk_score = None
        if ai_risk_score is not None:
            if ai_risk_score >= 70:
                combined_score = max(combined_score, ai_risk_score)
                risk_level = "HIGH_RISK"
            elif ai_risk_score >= 38 and combined_score < ai_risk_score:
                elevated = (
                    ai_risk_score
                    if source_kind == "audio"
                    else round(0.75 * ai_risk_score + 0.25 * combined_score)
                )
                combined_score = max(combined_score, min(100, elevated))
                risk_level = (
                    "HIGH_RISK"
                    if combined_score >= 70
                    else "CAUTION"
                    if combined_score >= 38
                    else "SAFE"
                )
            if risk_level != "SAFE" and not red_flags:
                red_flags.append(f"AI Semantic Threat Assessment: {ai_risk_score}% risk")

    # Merge exact risky words from rules, ML top scam tokens, and Groq (verified in input text)
    merged_risky: List[str] = []
    seen_risky = set()
    text_lower = cleaned_text.lower()
    ml_risky = ml.get("topScamWords", []) if risk_level != "SAFE" else []

    for word in rule_risky_words + (ai_output.get("riskyWords") or []) + ml_risky:
        w = str(word).strip()
        if not w:
            continue
        if w.lower() in text_lower and w.lower() not in seen_risky:
            seen_risky.add(w.lower())
            merged_risky.append(w)

    actions = ai_output.get("recommendedActions") or ai_output.get("actions") or []
    if isinstance(actions, str):
        actions = [part.strip() for part in actions.split(";") if part.strip()]
    elif not isinstance(actions, list):
        actions = [str(actions)]

    localized_flags = ai_output.get("redFlags")
    if isinstance(localized_flags, str):
        localized_flags = [part.strip() for part in localized_flags.split(";") if part.strip()]
    final_red_flags = (
        [str(f).strip() for f in localized_flags if str(f).strip()][:8]
        if isinstance(localized_flags, list) and any(str(f).strip() for f in localized_flags)
        else red_flags
    )

    resolved_category = str(ai_output.get("category") or "AI Threat Analysis").strip()
    resolved_hint = infer_category_hint(
        cleaned_text, category=resolved_category, explicit_hint=category_hint
    )

    return {
        "riskLevel": risk_level,
        "score": combined_score,
        "category": resolved_category,
        "categoryHint": resolved_hint,
        "redFlags": final_red_flags,
        "security_flags": security_flags,
        "explanation": str(ai_output.get("explanation") or "").strip(),
        "recommendedActions": [str(a).strip() for a in actions if str(a).strip()][:5],
        "riskyWords": merged_risky[:15],
        "layers": {
            "rules": rules,
            "ml": ml,
            "ai": {
                "model": used_model,
                "language": lang,
                "usedGroq": used_groq,
            },
        },
    }


async def scan_text_three_layers(
    text: str,
    language: str = "en",
    category_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Run all 3 stages (ML Prediction, Heuristic/URL Check, Groq Explanation)."""
    cleaned_text = (text or "").strip()
    ml = predict_ml_scam_probability(cleaned_text)
    rules = await analyze_rules_async(cleaned_text)
    return await finalize_scan_text_report(
        text=cleaned_text,
        ml=ml,
        rules=rules,
        language=language,
        category_hint=category_hint,
    )
