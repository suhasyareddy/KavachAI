import ipaddress
import os
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, urlunparse

import httpx
import idna
import tldextract


# Offline-safe Public Suffix List extractor (uses bundled snapshot, zero network latency)
_TLD_EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=())

MOBILE_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36"
)

MAX_REDIRECT_HOPS = 10

URL_SHORTENERS = {
    "tinyurl.com",
    "bit.ly",
    "goo.gl",
    "t.co",
    "ow.ly",
    "is.gd",
    "buff.ly",
    "cutt.ly",
    "rb.gy",
    "shorturl.at",
}

SUSPICIOUS_TLDS = {
    "xyz",
    "top",
    "click",
    "loan",
    "tk",
    "ml",
    "ga",
    "cf",
    "gq",
    "info",
    "buzz",
    "club",
    "vip",
}

DANGEROUS_FILE_EXTENSIONS = (".apk", ".exe", ".zip")

IMPERSONATED_BRAND_PATTERNS: List[Tuple[str, Tuple[str, ...]]] = [
    ("SBI", ("sbi", "onlinesbi", "sb1", "yono")),
    ("HDFC Bank", ("hdfc", "hdfcbnk", "hdfc-bank")),
    ("ICICI Bank", ("icici", "icic1", "icicibank")),
    ("Axis Bank", ("axisbank", "axis-bank", "ax1s")),
    ("Kotak Bank", ("kotak", "k0tak")),
    ("Canara Bank", ("canara", "canarabank")),
    ("Paytm", ("paytm", "paytmm", "p4ytm")),
    ("PhonePe", ("phonepe", "phonepay", "ph0nepe")),
    ("Google Pay / UPI", ("gpay", "googlepay", "bhimupi", "npci-upi")),
    ("BESCOM / Electricity", ("bescom", "besc0m", "mescom", "hescom", "bwssb")),
    ("TRAI", ("trai", "tra1")),
    ("India Post", ("indiapost", "lndiapost", "india-post")),
    ("EPFO", ("epfo", "epf0", "epfindia")),
    ("UIDAI / Aadhaar", ("uidai", "aadhaar", "maadhaar")),
    ("Parivahan / RTO", ("parivahan", "echallan", "vahan")),
    ("RBI", ("rbi", "reservebank")),
    ("Income Tax", ("incometax", "efiling")),
]

# Common Cyrillic / Greek / confusable homoglyphs mapped to Latin equivalents for impersonation checks
HOMOGLYPH_MAP = str.maketrans(
    {
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "у": "y",
        "х": "x",
        "і": "i",
        "ј": "j",
        "ѕ": "s",
        "ԁ": "d",
        "ɡ": "g",
        "ɑ": "a",
        "ο": "o",
        "α": "a",
        "ε": "e",
        "ι": "i",
        "κ": "k",
        "ν": "v",
        "ρ": "p",
        "τ": "t",
    }
)

OFFICIAL_DOMAINS = {
    "sbi.co.in",
    "onlinesbi.sbi",
    "hdfcbank.com",
    "icicibank.com",
    "axisbank.com",
    "kotak.com",
    "canarabank.com",
    "paytm.com",
    "phonepe.com",
    "pay.google.com",
    "npci.org.in",
    "bescom.co.in",
    "bescom.karnataka.gov.in",
    "trai.gov.in",
    "indiapost.gov.in",
    "epfindia.gov.in",
    "uidai.gov.in",
    "parivahan.gov.in",
    "rbi.org.in",
    "incometax.gov.in",
    "cybercrime.gov.in",
    "sancharsaathi.gov.in",
    "play.google.com",
    "fedex.com",
}

OFFICIAL_SUFFIXES = (".gov.in", ".nic.in", ".ac.in")

HTTP_URL_REGEX = re.compile(r"https?://[^\s<>\"')]+", re.I)
BARE_SHORTENER_REGEX = re.compile(
    r"(?<![/@\w.])(?:tinyurl\.com|bit\.ly|goo\.gl|t\.co|ow\.ly|is\.gd|buff\.ly|cutt\.ly|rb\.gy|shorturl\.at)/[^\s<>\"')]+",
    re.I,
)
EXECUTABLE_FILE_REGEX = re.compile(r"\b[\w.-]+\.(?:apk|exe|zip)\b", re.I)

URLHAUS_API_URL = "https://urlhaus-api.abuse.ch/v1/url/"


def _is_raw_ip(host: str) -> Optional[ipaddress._BaseAddress]:
    cleaned = (host or "").strip("[]")
    if not cleaned:
        return None
    try:
        return ipaddress.ip_address(cleaned)
    except ValueError:
        return None


def _is_official_domain(registered_domain: str, fqdn: str) -> bool:
    dom = (registered_domain or "").lower()
    full = (fqdn or "").lower()
    if dom in OFFICIAL_DOMAINS or full in OFFICIAL_DOMAINS:
        return True
    return any(full.endswith(suffix) or dom.endswith(suffix) for suffix in OFFICIAL_SUFFIXES)


def strip_credential_prefix(url: str) -> Tuple[str, bool, Optional[str]]:
    """
    Strip @ credential-masking prefixes from URLs (e.g., https://sbi.co.in@evil.top/login
    -> https://evil.top/login) so the real host is inspected and probed safely.
    """
    parsed = urlparse(url)
    if "@" not in parsed.netloc:
        return url, False, None

    userinfo, real_netloc = parsed.netloc.rsplit("@", 1)
    cleaned_url = urlunparse(
        (
            parsed.scheme,
            real_netloc,
            parsed.path,
            parsed.params,
            parsed.query,
            parsed.fragment,
        )
    )
    return cleaned_url, True, userinfo


def decode_punycode_host(host: str) -> Tuple[str, bool, bool]:
    """
    Decode Punycode/IDN hostnames (xn--...) via idna.
    Returns (decoded_host, is_punycode_or_idn, has_non_ascii_homograph).
    """
    raw_host = (host or "").strip().lower()
    if not raw_host:
        return "", False, False

    has_xn = "xn--" in raw_host
    has_non_ascii = any(ord(ch) > 127 for ch in raw_host)
    decoded = raw_host

    if has_xn:
        try:
            decoded = idna.decode(raw_host)
        except Exception:
            labels = []
            for label in raw_host.split("."):
                if label.startswith("xn--"):
                    try:
                        labels.append(idna.decode(label))
                    except Exception:
                        labels.append(label)
                else:
                    labels.append(label)
            decoded = ".".join(labels)

    decoded_has_non_ascii = any(ord(ch) > 127 for ch in decoded)
    return decoded, (has_xn or has_non_ascii), decoded_has_non_ascii


def extract_urls_from_text(text: str) -> Tuple[List[str], List[str]]:
    """
    Extract all HTTP(S) and bare shortener URLs, plus standalone .apk/.exe/.zip references.
    Returns (urls_to_probe, standalone_binary_tokens).
    """
    urls: List[str] = []
    seen = set()

    for match in HTTP_URL_REGEX.finditer(text or ""):
        u = match.group(0).rstrip(".,;!?")
        if u and u not in seen:
            seen.add(u)
            urls.append(u)

    for match in BARE_SHORTENER_REGEX.finditer(text or ""):
        raw = match.group(0).rstrip(".,;!?")
        normalized = f"https://{raw}"
        if raw not in seen and normalized not in seen:
            seen.add(normalized)
            urls.append(normalized)

    binaries: List[str] = []
    for match in EXECUTABLE_FILE_REGEX.finditer(text or ""):
        token = match.group(0).rstrip(".,;!?")
        if not any(token.lower() in u.lower() for u in urls) and token not in binaries:
            binaries.append(token)

    return urls, binaries


async def _check_urlhaus(
    final_url: str,
    client: httpx.AsyncClient,
) -> Dict[str, Any]:
    """Query free abuse.ch URLhaus API (optional auth key) for known malware URLs."""
    if os.getenv("ENABLE_URLHAUS_CHECK", "true").strip().lower() in ("0", "false", "no"):
        return {"checked": False, "status": "disabled", "malicious": False, "tags": []}

    parsed = urlparse(final_url)
    ip_obj = _is_raw_ip(parsed.hostname or "")
    if ip_obj and (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local):
        return {"checked": False, "status": "skipped_private", "malicious": False, "tags": []}

    headers = {}
    auth_key = os.getenv("URLHAUS_AUTH_KEY", "").strip()
    if auth_key:
        headers["Auth-Key"] = auth_key

    try:
        resp = await client.post(
            URLHAUS_API_URL,
            data={"url": final_url},
            headers=headers,
            timeout=2.5,
        )
        if resp.status_code != 200:
            return {"checked": False, "status": f"http_{resp.status_code}", "malicious": False, "tags": []}
        payload = resp.json()
        q_status = str(payload.get("query_status") or "").lower()
        if q_status == "ok":
            tags = payload.get("tags") or []
            threat = str(payload.get("threat") or "malware_download")
            return {
                "checked": True,
                "status": "listed",
                "malicious": True,
                "threat": threat,
                "tags": [str(t) for t in tags[:5]],
            }
        return {"checked": True, "status": q_status or "no_results", "malicious": False, "tags": []}
    except Exception:
        return {"checked": False, "status": "unavailable", "malicious": False, "tags": []}


async def _resolve_head_chain(
    url: str,
    client: httpx.AsyncClient,
) -> Tuple[str, List[str], Dict[str, str], Optional[str]]:
    """
    Safely resolve full multi-hop redirect chain (up to 10 hops) via HEAD requests
    using a mobile User-Agent so zero malware payload is downloaded.
    """
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    ip_obj = _is_raw_ip(host)
    if ip_obj and (ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved):
        return url, [url], {}, "Skipped network probe for private/reserved IP"

    try:
        # Enforce mobile User-Agent and up to 10 hops cleanly
        resp = await client.head(
            url,
            follow_redirects=True,
            timeout=5.0,
            headers={"User-Agent": MOBILE_USER_AGENT},
        )
        chain = [str(r.url) for r in resp.history[:MAX_REDIRECT_HOPS]] + [str(resp.url)]
        deduped_chain: List[str] = []
        for item in chain:
            if not deduped_chain or deduped_chain[-1] != item:
                deduped_chain.append(item)

        headers_info = {
            "contentType": str(resp.headers.get("content-type") or "").lower(),
            "contentDisposition": str(resp.headers.get("content-disposition") or "").lower(),
        }
        return str(resp.url), deduped_chain, headers_info, None
    except Exception as exc:
        return url, [url], {}, type(exc).__name__


def _analyze_url_flags(
    original_url: str,
    final_url: str,
    redirect_chain: List[str],
    headers_info: Dict[str, str],
    urlhaus_info: Dict[str, Any],
    had_at_masking: bool = False,
    at_userinfo: Optional[str] = None,
) -> Dict[str, Any]:
    """Inspect original + final destination URL for credential masking, Punycode, redirects, binaries, IPs, TLDs, and impersonation."""
    orig_parsed = urlparse(original_url)
    orig_host_raw = (orig_parsed.hostname or "").lower()
    orig_decoded_host, orig_is_idn, orig_has_homograph = decode_punycode_host(orig_host_raw)
    orig_ext = _TLD_EXTRACTOR(orig_decoded_host or orig_host_raw)
    orig_domain = (orig_ext.top_domain_under_public_suffix or orig_decoded_host or orig_host_raw).lower()

    final_parsed = urlparse(final_url)
    final_host_raw = (final_parsed.hostname or "").lower()
    final_decoded_host, final_is_idn, final_has_homograph = decode_punycode_host(final_host_raw)
    final_ext = _TLD_EXTRACTOR(final_decoded_host or final_host_raw)
    final_domain = (final_ext.top_domain_under_public_suffix or final_decoded_host or final_host_raw).lower()
    final_tld = (final_ext.suffix or "").lower().lstrip(".")

    is_shortener = orig_domain in URL_SHORTENERS or orig_host_raw in URL_SHORTENERS
    flags: List[str] = []
    security_flags: List[str] = []

    if had_at_masking:
        flags.append(
            f"Credential-masking '@' prefix hides true host '{orig_domain}' behind '{at_userinfo}'"
        )
        security_flags.append("Credential-masking @ prefix")

    if orig_is_idn or final_is_idn:
        shown_decoded = final_decoded_host or orig_decoded_host
        flags.append(f"Punycode / IDN domain detected (decoded: '{shown_decoded}')")
        security_flags.append("Punycode domain")
        if orig_has_homograph or final_has_homograph:
            security_flags.append("IDN homograph")

    if is_shortener:
        flags.append(f"URL shortener used ({orig_domain})")
        security_flags.append("URL shortener")

    # 1. Redirect mismatch / Multi-hop redirect
    if len(redirect_chain) > 1:
        security_flags.append("Multi-hop redirect")
        if final_domain and orig_domain and final_domain != orig_domain:
            flags.append(
                f"Redirect mismatch: '{orig_domain}' redirects to different destination '{final_domain}'"
            )

    # 2. Direct .apk, .exe, or .zip file downloads
    final_path = (final_parsed.path or "").lower()
    orig_path = (orig_parsed.path or "").lower()
    content_disp = headers_info.get("contentDisposition", "")
    content_type = headers_info.get("contentType", "")

    matched_ext = next(
        (
            ext
            for ext in DANGEROUS_FILE_EXTENSIONS
            if final_path.endswith(ext)
            or orig_path.endswith(ext)
            or f"{ext}" in content_disp
        ),
        None,
    )
    if matched_ext:
        flags.append(f"Direct {matched_ext} file download link")
        security_flags.append(f"Direct {matched_ext} download")
    elif "application/vnd.android.package-archive" in content_type:
        flags.append("Direct .apk package download header")
        security_flags.append("Direct .apk download")

    # 3. Raw IP address instead of domain name
    if _is_raw_ip(final_host_raw) or _is_raw_ip(orig_host_raw):
        flags.append(f"Raw IP address used instead of domain ({final_host_raw or orig_host_raw})")
        security_flags.append("Raw IP address")

    # 4. Suspicious free/high-risk TLDs (.xyz, .top, .click, .loan, .tk, .ml, etc.)
    tld_parts = set(final_tld.split(".")) if final_tld else set()
    matched_tlds = sorted(tld_parts & SUSPICIOUS_TLDS)
    if matched_tlds:
        flags.append(f"Suspicious high-risk TLD (.{matched_tlds[0]})")
        security_flags.append(f"High-risk TLD (.{matched_tlds[0]})")

    # 5. Typosquatting / impersonation (normalize homoglyphs first)
    if not _is_official_domain(final_domain, final_decoded_host) and final_domain not in URL_SHORTENERS:
        normalized_host = final_decoded_host.translate(HOMOGLYPH_MAP)
        normalized_userinfo = (at_userinfo or "").lower().translate(HOMOGLYPH_MAP)
        inspect_target = f"{normalized_host} {final_path} {normalized_userinfo}".lower()
        impersonated: List[str] = []
        for brand_name, keywords in IMPERSONATED_BRAND_PATTERNS:
            if any(kw in inspect_target for kw in keywords):
                impersonated.append(brand_name)
        if impersonated:
            flags.append(
                f"Possible impersonation/typosquatting of {', '.join(impersonated[:2])} on unverified domain '{final_domain or final_decoded_host}'"
            )
            security_flags.append("Brand typosquatting/impersonation")

    # 6. URLhaus malware reputation hit
    if urlhaus_info.get("malicious"):
        tags_str = ", ".join(urlhaus_info.get("tags") or [])
        flags.append(
            "Listed in abuse.ch URLhaus as malware distribution"
            + (f" ({tags_str})" if tags_str else "")
        )
        security_flags.append("URLhaus malware distribution")

    chain_summary = " → ".join(redirect_chain) if redirect_chain else original_url

    return {
        "originalUrl": original_url,
        "finalUrl": final_url,
        "decodedHost": final_decoded_host or final_host_raw,
        "redirectChain": redirect_chain,
        "chainSummary": chain_summary,
        "isShortener": is_shortener,
        "originalDomain": orig_domain,
        "finalDomain": final_domain,
        "tld": final_tld,
        "redFlags": list(dict.fromkeys(flags)),
        "securityFlags": list(dict.fromkeys(security_flags)),
        "urlhausStatus": urlhaus_info.get("status", "unchecked"),
    }


async def inspect_urls_in_text(
    text: str,
    http_client: Optional[httpx.AsyncClient] = None,
) -> List[Dict[str, Any]]:
    """
    Extract all URLs from text, strip @ credential-masking prefixes, decode Punycode/IDN,
    resolve up to 10 redirect hops with HEAD + mobile User-Agent, inspect flags, and check URLhaus.
    """
    urls, binaries = extract_urls_from_text(text)
    results: List[Dict[str, Any]] = []

    if urls:
        owns_client = http_client is None
        client = http_client or httpx.AsyncClient(
            follow_redirects=True,
            max_redirects=MAX_REDIRECT_HOPS,
            timeout=5.0,
            headers={"User-Agent": MOBILE_USER_AGENT},
        )
        try:
            for raw_url in urls[:5]:
                stripped_url, had_at, at_userinfo = strip_credential_prefix(raw_url)
                final_url, chain, headers_info, _ = await _resolve_head_chain(stripped_url, client)
                # Strip @ if any redirect target also attempted credential masking
                final_stripped, final_had_at, final_userinfo = strip_credential_prefix(final_url)
                urlhaus_info = await _check_urlhaus(final_stripped, client)
                results.append(
                    _analyze_url_flags(
                        original_url=raw_url,
                        final_url=final_stripped,
                        redirect_chain=[raw_url] + chain if had_at and chain[0] != raw_url else chain,
                        headers_info=headers_info,
                        urlhaus_info=urlhaus_info,
                        had_at_masking=had_at or final_had_at,
                        at_userinfo=at_userinfo or final_userinfo,
                    )
                )
        finally:
            if owns_client:
                await client.aclose()

    for token in binaries:
        ext = "." + token.rsplit(".", 1)[-1].lower()
        results.append(
            {
                "originalUrl": token,
                "finalUrl": token,
                "decodedHost": "local-attachment",
                "redirectChain": [token],
                "chainSummary": token,
                "isShortener": False,
                "originalDomain": "local-attachment",
                "finalDomain": "local-attachment",
                "tld": ext.lstrip("."),
                "redFlags": [f"Direct {ext} executable/archive attachment reference"],
                "securityFlags": [f"Direct {ext} attachment"],
                "urlhausStatus": "skipped",
            }
        )

    return results
