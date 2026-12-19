import io
import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Dict, List, Optional, Tuple

from groq import AsyncGroq, NotFoundError


SCAN_APK_MAX_BYTES = 50 * 1024 * 1024  # 50 MB
SCAN_APK_MAX_FILES = 15000
SCAN_APK_MAX_SINGLE_FILE_BYTES = 64 * 1024 * 1024  # 64 MB per archive entry
SCAN_APK_MAX_TOTAL_UNCOMPRESSED_BYTES = 250 * 1024 * 1024  # 250 MB total unpacked
SCAN_APK_MAX_COMPRESSION_RATIO = 50.0
SCAN_APK_RATIO_MIN_BYTES = 64 * 1024  # Enforce ratio check on compressed entries >= 64 KB
SCAN_APK_MANIFEST_MAX_BYTES = 16 * 1024 * 1024  # Bounded read cap for manifest inspection
SCAN_APK_ALLOWED_MIME_TYPES = (
    "application/vnd.android.package-archive",
    "application/octet-stream",
    "application/zip",
    "application/x-zip-compressed",
)

# Dangerous permissions and what they allow an attacker/scammer to do
DANGEROUS_PERMISSION_CATALOG: Dict[str, Dict[str, Any]] = {
    "READ_SMS": {
        "weight": 35,
        "risk": "Lets the app silently read your incoming SMS messages, including bank OTPs and transaction alerts.",
    },
    "RECEIVE_SMS": {
        "weight": 35,
        "risk": "Lets the app intercept incoming bank OTPs and verification codes in real time before you see them.",
    },
    "SEND_SMS": {
        "weight": 22,
        "risk": "Lets the app send SMS messages without your consent (e.g., triggering UPI registration or forwarding stolen codes).",
    },
    "SYSTEM_ALERT_WINDOW": {
        "weight": 30,
        "risk": "Lets the app draw fake or invisible overlay screens on top of your banking and UPI apps to capture PINs.",
    },
    "BIND_ACCESSIBILITY_SERVICE": {
        "weight": 40,
        "risk": "Grants remote-control-like screen reading and auto-tap access, allowing scammers to read balances and tap 'Pay' automatically.",
    },
    "READ_CONTACTS": {
        "weight": 20,
        "risk": "Lets the app harvest your entire contact list so scammers can extort or target your family and colleagues.",
    },
    "REQUEST_INSTALL_PACKAGES": {
        "weight": 25,
        "risk": "Lets the app prompt or drop additional malicious APK files onto your phone.",
    },
    "BIND_DEVICE_ADMIN": {
        "weight": 30,
        "risk": "Makes the app act as a device administrator, making it very hard for you to uninstall it.",
    },
    "BIND_NOTIFICATION_LISTENER_SERVICE": {
        "weight": 28,
        "risk": "Lets the app read all incoming notifications, including bank OTPs and WhatsApp/email alerts.",
    },
    "READ_CALL_LOG": {
        "weight": 15,
        "risk": "Lets the app monitor who calls you and extract banking/verification call details.",
    },
    "READ_PHONE_STATE": {
        "weight": 8,
        "risk": "Allows reading device identifiers, SIM state, and incoming call numbers.",
    },
    "INTERNET": {
        "weight": 5,
        "risk": "Allows transmitting data (including stolen OTPs or contacts) over the internet to an external server.",
    },
}

# Dangerous combinations frequently abused by Indian banking/RTO/KYC trojan APKs
DANGEROUS_COMBINATIONS: List[Dict[str, Any]] = [
    {
        "name": "Bank OTP Theft & Exfiltration Combo",
        "requires_any_a": {"READ_SMS", "RECEIVE_SMS"},
        "requires_any_b": {"INTERNET", "SEND_SMS"},
        "bonus": 25,
        "explanation": "Allows the app to intercept your incoming bank OTPs via SMS and immediately send them to a scammer's server.",
    },
    {
        "name": "UPI Overlay & Auto-Tap Takeover Combo",
        "requires_any_a": {"SYSTEM_ALERT_WINDOW"},
        "requires_any_b": {"BIND_ACCESSIBILITY_SERVICE"},
        "bonus": 30,
        "explanation": "Allows scammers to display fake banking/PIN screens over real apps and automatically tap buttons to transfer money.",
    },
    {
        "name": "Full Account Drain (OTP + Screen Control) Combo",
        "requires_any_a": {"READ_SMS", "RECEIVE_SMS"},
        "requires_any_b": {"BIND_ACCESSIBILITY_SERVICE", "SYSTEM_ALERT_WINDOW"},
        "bonus": 30,
        "explanation": "Combines SMS OTP interception with screen overlay or accessibility control to drain bank accounts silently.",
    },
    {
        "name": "Contact Harvesting & Extortion Combo",
        "requires_any_a": {"READ_CONTACTS"},
        "requires_any_b": {"INTERNET", "READ_SMS", "SEND_SMS"},
        "bonus": 18,
        "explanation": "Lets scammers steal your phonebook and combine it with SMS/internet access for extortion or spreading fake APK invites.",
    },
    {
        "name": "Malicious Secondary Payload Dropper Combo",
        "requires_any_a": {"REQUEST_INSTALL_PACKAGES"},
        "requires_any_b": {"INTERNET"},
        "bonus": 18,
        "explanation": "Allows downloading and prompting installation of extra trojan apps outside Google Play.",
    },
]

SUSPICIOUS_APK_NAME_KEYWORDS = (
    "challan",
    "echallan",
    "rto",
    "parivahan",
    "bescom",
    "kyc",
    "wedding",
    "invite",
    "marriage",
    "pmkisan",
    "pm_kisan",
    "yojana",
    "sbi",
    "hdfc",
    "icici",
    "update",
    "reward",
    "bonus",
)


def _is_unsafe_zip_path(entry_name: str) -> bool:
    normalized = (entry_name or "").replace("\\", "/")
    if normalized.startswith("/"):
        return True
    parts = [part for part in normalized.split("/") if part]
    return ".." in parts


def read_zip_entry_bounded(
    zf: zipfile.ZipFile,
    entry_name: str,
    max_bytes: int = SCAN_APK_MANIFEST_MAX_BYTES,
) -> bytes:
    """Stream-read a ZIP entry with a hard byte ceiling to defeat spoofed header sizes."""
    total_read = 0
    chunks: List[bytes] = []
    with zf.open(entry_name, "r") as stream:
        while True:
            chunk = stream.read(65536)
            if not chunk:
                break
            total_read += len(chunk)
            if total_read > max_bytes:
                raise RuntimeError(
                    f"APK entry '{entry_name}' exceeded safe decompressed read limit ({max_bytes // (1024 * 1024)} MB)."
                )
            chunks.append(chunk)
    return b"".join(chunks)


def validate_apk_zip_safety(file_bytes: bytes) -> Optional[str]:
    """
    Inspect ZIP central directory metadata without unpacking to reject ZIP
    decompression bombs, excessive entry counts, oversized files, path traversal,
    and malformed archives before invoking Androguard.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            infos = zf.infolist()
            if not infos:
                return "The uploaded APK archive contains no files."

            if len(infos) > SCAN_APK_MAX_FILES:
                return (
                    f"APK archive contains too many files ({len(infos):,}). "
                    f"Maximum allowed is {SCAN_APK_MAX_FILES:,} entries."
                )

            total_uncompressed = 0
            for info in infos:
                if _is_unsafe_zip_path(info.filename):
                    return "APK archive contains unsafe path traversal entries and was rejected."

                if info.file_size < 0 or info.compress_size < 0:
                    return "APK archive contains invalid entry size metadata."

                if info.file_size > SCAN_APK_MAX_SINGLE_FILE_BYTES:
                    mb = info.file_size / (1024 * 1024)
                    return (
                        f"APK entry '{info.filename[:64]}' is too large uncompressed "
                        f"({mb:.1f} MB). Maximum allowed single file size is 64 MB."
                    )

                total_uncompressed += info.file_size
                if total_uncompressed > SCAN_APK_MAX_TOTAL_UNCOMPRESSED_BYTES:
                    mb = total_uncompressed / (1024 * 1024)
                    return (
                        f"APK total uncompressed size ({mb:.1f} MB) exceeds the safe 250 MB limit "
                        "(potential ZIP decompression bomb)."
                    )

                if info.compress_type != zipfile.ZIP_STORED and info.file_size > 0:
                    if info.compress_size <= 0:
                        return "APK archive contains invalid compressed stream metadata (potential ZIP bomb)."
                    if info.file_size >= SCAN_APK_RATIO_MIN_BYTES:
                        ratio = info.file_size / info.compress_size
                        if ratio > SCAN_APK_MAX_COMPRESSION_RATIO:
                            return (
                                f"APK entry '{info.filename[:64]}' has a suspicious compression ratio "
                                f"({ratio:.1f}:1, max safe ratio is {int(SCAN_APK_MAX_COMPRESSION_RATIO)}:1)."
                            )

            # Guard against spoofed central-directory sizes on AndroidManifest.xml
            names = set(zf.namelist())
            if "AndroidManifest.xml" in names:
                read_zip_entry_bounded(zf, "AndroidManifest.xml", max_bytes=SCAN_APK_MANIFEST_MAX_BYTES)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError, ValueError, OSError) as exc:
        if isinstance(exc, RuntimeError) and "decompressed read limit" in str(exc):
            return str(exc)
        return "Uploaded APK archive is corrupted, malformed, or unsafe to decompress."

    return None


def validate_scan_apk(
    filename: Optional[str],
    content_type: Optional[str],
    file_bytes: bytes,
) -> Optional[str]:
    """Validate uploaded .apk filename, MIME type, size, and ZIP decompression safety."""
    lower_name = (filename or "").lower()
    if not lower_name.endswith(".apk"):
        return "Invalid file type. Only .apk files are allowed."

    if content_type:
        mime = content_type.split(";")[0].strip().lower()
        if mime and mime not in SCAN_APK_ALLOWED_MIME_TYPES:
            return f"Invalid MIME type '{mime}'. Expected an Android .apk archive."

    if len(file_bytes) <= 0:
        return "The uploaded APK file appears to be empty."

    if len(file_bytes) > SCAN_APK_MAX_BYTES:
        mb = len(file_bytes) / (1024 * 1024)
        return f"APK is too large ({mb:.2f} MB). Maximum allowed size is 50 MB."

    if not zipfile.is_zipfile(io.BytesIO(file_bytes)):
        return "Uploaded file is not a valid APK/ZIP archive."

    zip_safety_error = validate_apk_zip_safety(file_bytes)
    if zip_safety_error:
        return zip_safety_error

    return None


def _short_perm(perm: str) -> str:
    return perm.rsplit(".", 1)[-1].strip().upper()


def _extract_manifest_from_plain_xml(xml_bytes: bytes) -> Tuple[Optional[str], Optional[str], List[str]]:
    """Fallback parser if a test APK contains plain-text XML instead of compiled binary AXML."""
    root = ET.fromstring(xml_bytes.decode("utf-8", errors="ignore"))
    package_name = root.attrib.get("package")
    app_name: Optional[str] = None
    perms: List[str] = []

    for elem in root.iter():
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag == "application":
            for k, v in elem.attrib.items():
                if k.endswith("label") and v:
                    app_name = v
        for k, v in elem.attrib.items():
            if k.endswith("name") or k.endswith("permission"):
                if "permission." in v or v.upper() in DANGEROUS_PERMISSION_CATALOG:
                    perms.append(v)

    return package_name, app_name, sorted(set(perms))


def inspect_apk_safely(file_bytes: bytes) -> Dict[str, Any]:
    """
    Safely inspect AndroidManifest.xml inside an APK without executing any code.
    Enforces ZIP decompression-bomb checks first, then uses androguard (primary).
    """
    safety_error = validate_apk_zip_safety(file_bytes)
    if safety_error:
        raise RuntimeError(safety_error)

    from androguard.core.apk import APK
    from loguru import logger

    logger.disable("androguard")

    package_name: Optional[str] = None
    app_name: Optional[str] = None
    permissions: List[str] = []
    inspector_used = "androguard"

    try:
        apk = APK(file_bytes, raw=True)
        package_name = apk.get_package() or None
        try:
            app_name = apk.get_app_name() or None
        except Exception:
            app_name = None

        perms_set = set(apk.get_permissions() or [])

        # Also inspect parsed manifest XML elements for service/receiver permission attributes
        # such as android.permission.BIND_ACCESSIBILITY_SERVICE
        try:
            manifest_xml = apk.get_android_manifest_xml()
            if manifest_xml is not None:
                for elem in manifest_xml.iter():
                    for attr_key, attr_val in elem.attrib.items():
                        val_str = str(attr_val or "").strip()
                        if (
                            "permission." in val_str
                            or _short_perm(val_str) in DANGEROUS_PERMISSION_CATALOG
                        ) and (
                            attr_key.endswith("permission") or attr_key.endswith("name")
                        ):
                            perms_set.add(val_str)
        except Exception:
            pass

        permissions = sorted(p for p in perms_set if p)

        # If androguard parsed an uncompiled/plain-text XML manifest (e.g., synthetic APK)
        if not package_name and not permissions:
            with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                if "AndroidManifest.xml" in zf.namelist():
                    manifest_raw = read_zip_entry_bounded(
                        zf, "AndroidManifest.xml", max_bytes=SCAN_APK_MANIFEST_MAX_BYTES
                    )
                    if manifest_raw.lstrip().startswith(b"<"):
                        package_name, app_name, permissions = _extract_manifest_from_plain_xml(
                            manifest_raw
                        )
                        inspector_used = "androguard+xml-fallback"
    except Exception as andro_err:
        # Handle plain-text XML manifests cleanly if not compiled AXML
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
                if "AndroidManifest.xml" not in zf.namelist():
                    raise RuntimeError("Missing AndroidManifest.xml inside APK archive.")
                manifest_raw = read_zip_entry_bounded(
                    zf, "AndroidManifest.xml", max_bytes=SCAN_APK_MANIFEST_MAX_BYTES
                )

            if manifest_raw.lstrip().startswith(b"<"):
                package_name, app_name, permissions = _extract_manifest_from_plain_xml(
                    manifest_raw
                )
                inspector_used = "androguard+xml-fallback"
            else:
                raise RuntimeError(f"Androguard could not parse AndroidManifest.xml: {andro_err}")
        except Exception as fallback_err:
            raise RuntimeError(f"Failed to inspect APK manifest: {fallback_err}") from fallback_err

    return {
        "packageName": package_name,
        "appName": app_name,
        "permissions": permissions,
        "inspectorLibrary": inspector_used,
    }


async def _generate_plain_english_apk_summary(
    filename: str,
    verdict: str,
    package_name: Optional[str],
    dangerous_perms: List[Dict[str, str]],
    flagged_combos: List[Dict[str, Any]],
    language: str = "en",
) -> Tuple[str, str, List[str]]:
    """Build deterministic plain-English verdict explanation, optionally refined by Groq."""
    # Deterministic plain-English baseline
    if verdict == "RED":
        category = "Malicious / High-Risk Trojan APK"
        combo_text = (
            f" It combines {flagged_combos[0]['name']} ({flagged_combos[0]['explanation'].rstrip('.')})."
            if flagged_combos
            else ""
        )
        perm_summary = (
            " ".join(d["risk"] for d in dangerous_perms[:2])
            if dangerous_perms
            else "Sideloaded APKs outside Google Play frequently disguise banking trojans."
        )
        explanation = (
            f"Do not install this APK ({package_name or filename}): its requested permissions pose a severe financial and privacy threat.{combo_text} "
            f"{perm_summary}"
        ).strip()
        actions = [
            "Do NOT install this .apk file — delete it from your Downloads folder immediately.",
            "Only install banking, utility, or government apps from the official Google Play Store.",
            "If already installed: turn off mobile data/Wi-Fi, uninstall it, and call 1930 + your bank.",
        ]
    elif verdict == "YELLOW":
        category = "Suspicious Sideloaded APK — Verify Publisher"
        perm_summary = (
            dangerous_perms[0]["risk"]
            if dangerous_perms
            else "Installing apps outside the official Google Play Store bypasses Play Protect security checks."
        )
        explanation = (
            f"This APK ({package_name or filename}) is sideloaded outside Google Play and requests sensitive permissions. "
            f"{perm_summary}"
        )
        actions = [
            "Avoid installing .apk files received over WhatsApp, Telegram, or SMS links.",
            "Search for the official app directly on the Google Play Store instead.",
        ]
    else:
        category = "Low-Risk APK Manifest (No Dangerous Permissions)"
        explanation = (
            f"No high-risk SMS, accessibility, overlay, or contact-stealing permissions were found in {package_name or filename}. "
            "However, you should still prefer installing apps directly from the Google Play Store."
        )
        actions = [
            "Verify the publisher and digital signature before installing any APK manually.",
        ]

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return category, explanation, actions

    try:
        configured = os.getenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile").strip() or "llama-3.3-70b-versatile"
        candidates = list(dict.fromkeys([configured, "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]))
        lang_map = {
            "en": "English",
            "kn": "Kannada",
            "hi": "Hindi",
            "te": "Telugu",
        }
        target_lang = lang_map.get(language, "English")
        prompt = (
            f"Target language: {target_lang}\n"
            f"Verdict: {verdict}\n"
            f"Filename: {filename}\n"
            f"Package Name: {package_name or 'Unknown'}\n"
            f"Dangerous Permissions: {dangerous_perms}\n"
            f"Flagged Permission Combinations: {flagged_combos}\n\n"
            "Return ONLY JSON with keys:\n"
            '{"category": "<concise 3-7 word title>", '
            '"explanation": "<2-3 plain-language sentences explaining exactly what these permissions let a scammer do, such as reading bank OTPs or taking over the screen>", '
            '"recommendedActions": ["<step 1>", "<step 2>"]}'
        )
        async with AsyncGroq(api_key=api_key, timeout=6.0) as client:
            for model_name in candidates:
                try:
                    completion = await client.chat.completions.create(
                        model=model_name,
                        temperature=0.1,
                        max_tokens=1200,
                        response_format={"type": "json_object"},
                        messages=[
                            {
                                "role": "system",
                                "content": "You are KavachAI, an Android mobile security analyst explaining APK malware risks in plain language.",
                            },
                            {"role": "user", "content": prompt},
                        ],
                    )
                    raw = json.loads(completion.choices[0].message.content or "{}")
                    ai_cat = str(raw.get("category") or category).strip()
                    ai_exp = str(raw.get("explanation") or explanation).strip()
                    ai_acts = raw.get("recommendedActions") or actions
                    if isinstance(ai_acts, list) and ai_acts:
                        actions = [str(a).strip() for a in ai_acts if str(a).strip()][:5]
                    return ai_cat, ai_exp, actions
                except NotFoundError:
                    continue
        return category, explanation, actions
    except Exception:
        return category, explanation, actions


async def scan_apk_file(
    file_bytes: bytes,
    filename: str,
    language: str = "en",
) -> Dict[str, Any]:
    """Inspect AndroidManifest.xml safely and return Red/Yellow/Green verdict & permission risks."""
    manifest_info = inspect_apk_safely(file_bytes)
    package_name = manifest_info["packageName"]
    app_name = manifest_info["appName"]
    permissions = manifest_info["permissions"]

    short_to_full: Dict[str, str] = {}
    for p in permissions:
        short_to_full[_short_perm(p)] = p

    short_set = set(short_to_full.keys())

    # Identify individual dangerous permissions
    dangerous_permissions: List[Dict[str, str]] = []
    score = 0
    for short_name, meta in DANGEROUS_PERMISSION_CATALOG.items():
        if short_name in short_set:
            if short_name != "INTERNET":
                dangerous_permissions.append(
                    {
                        "permission": short_to_full[short_name],
                        "shortName": short_name,
                        "risk": meta["risk"],
                    }
                )
            score += meta["weight"]

    # Identify dangerous permission combinations
    flagged_combinations: List[Dict[str, Any]] = []
    for combo in DANGEROUS_COMBINATIONS:
        matched_a = sorted(short_set & combo["requires_any_a"])
        matched_b = sorted(short_set & combo["requires_any_b"])
        if matched_a and matched_b:
            involved = [short_to_full[s] for s in matched_a + matched_b]
            flagged_combinations.append(
                {
                    "name": combo["name"],
                    "permissions": involved,
                    "explanation": combo["explanation"],
                }
            )
            score += combo["bonus"]

    # Filename/package social-engineering lure check (e.g., RTO-eChallan, Wedding_Invite, KYC)
    combined_name = f"{filename} {package_name or ''} {app_name or ''}".lower()
    matched_lures = [kw for kw in SUSPICIOUS_APK_NAME_KEYWORDS if kw in combined_name]
    if matched_lures:
        score += 20

    score = max(0, min(100, score))

    critical_single = short_set & {
        "READ_SMS",
        "RECEIVE_SMS",
        "BIND_ACCESSIBILITY_SERVICE",
        "SYSTEM_ALERT_WINDOW",
        "BIND_DEVICE_ADMIN",
    }

    if flagged_combinations or len(critical_single) >= 2 or (critical_single and matched_lures) or score >= 70:
        verdict = "RED"
        risk_level = "HIGH_RISK"
        score = max(score, 82)
    elif dangerous_permissions or matched_lures or score >= 30:
        verdict = "YELLOW"
        risk_level = "CAUTION"
        score = max(35, min(69, score))
    else:
        verdict = "GREEN"
        risk_level = "SAFE"
        score = min(25, score)

    red_flags: List[str] = []
    for combo in flagged_combinations:
        red_flags.append(f"Dangerous Combo: {combo['name']}")
    for dp in dangerous_permissions[:4]:
        red_flags.append(f"Dangerous Permission: {dp['shortName']}")
    if matched_lures:
        red_flags.append(
            f"Suspicious Scam-Lure App Name ({', '.join(matched_lures[:3])})"
        )

    category, explanation, actions = await _generate_plain_english_apk_summary(
        filename=filename,
        verdict=verdict,
        package_name=package_name,
        dangerous_perms=dangerous_permissions,
        flagged_combos=flagged_combinations,
        language=language,
    )

    return {
        "verdict": verdict,
        "riskLevel": risk_level,
        "score": score,
        "category": category,
        "packageName": package_name,
        "appName": app_name,
        "permissions": permissions,
        "dangerousPermissions": dangerous_permissions,
        "flaggedCombinations": flagged_combinations,
        "redFlags": red_flags[:6],
        "explanation": explanation,
        "recommendedActions": actions,
        "inspectorLibrary": manifest_info["inspectorLibrary"],
    }
