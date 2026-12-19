import asyncio
import ipaddress
import logging
import os
import re
import socket
import time
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse, urlunparse

import httpx
import idna
import tldextract


logger = logging.getLogger("kavachai.url_inspector")

# Offline-safe Public Suffix List extractor (uses bundled snapshot, zero network latency)
_TLD_EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=())

MOBILE_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Mobile Safari/537.36"
)

MAX_REDIRECT_HOPS = 5
HEAD_TIMEOUT_SECONDS = 4.0
TOTAL_PROBE_TIMEOUT_SECONDS = 12.0
_ALLOWED_SCHEMES = {"http", "https"}
_REDIRECT_STATUS_CODES = {301, 302, 303, 307, 308}

_BLOCKED_INTERNAL_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata.goog",
    "metadata",
    "instance-data",
    "instance-data.ec2.internal",
}
_BLOCKED_HOST_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".localdomain",
    ".home.arpa",
)
_BLOCKED_NETWORKS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),  # CGNAT & Alibaba Cloud metadata 100.100.100.200
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local & AWS/GCP/Azure IMDS 169.254.169.254
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),  # Includes AWS IPv6 IMDS fd00:ec2::254
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("ff00::/8"),
    ipaddress.ip_network("2001:db8::/32"),
)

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
    cleaned = (host or "").strip().strip("[]")
    if "%" in cleaned:
        cleaned = cleaned.split("%", 1)[0]
    if not cleaned:
        return None
    try:
        return ipaddress.ip_address(cleaned)
    except ValueError:
        return None


def _check_ip_public(raw_ip: str) -> Optional[str]:
    """
    Validate that an IP address is strictly globally routable public IPv4/IPv6.
    Returns None when safe, or a descriptive block reason when non-public/blocked.
    """
    cleaned = (raw_ip or "").strip().strip("[]")
    if not cleaned:
        return "Empty destination IP"
    if "%" in cleaned:
        return f"Scoped/zone IP blocked ({cleaned})"
    try:
        ip_obj = ipaddress.ip_address(cleaned)
    except ValueError:
        return f"Malformed IP address ({cleaned})"

    candidates: List[ipaddress._BaseAddress] = [ip_obj]
    if isinstance(ip_obj, ipaddress.IPv6Address):
        if ip_obj.ipv4_mapped is not None:
            candidates.append(ip_obj.ipv4_mapped)
        if ip_obj.sixtofour is not None:
            candidates.append(ip_obj.sixtofour)
        if ip_obj.teredo is not None:
            candidates.extend(ip_obj.teredo)

    for cand in candidates:
        for net in _BLOCKED_NETWORKS:
            if cand in net:
                if str(cand) in ("169.254.169.254", "169.254.169.253", "169.254.170.2", "100.100.100.200", "fd00:ec2::254"):
                    return f"Cloud metadata IP blocked ({cand})"
                return f"Non-public/restricted IP blocked ({cand})"
        if (
            cand.is_private
            or cand.is_loopback
            or cand.is_link_local
            or cand.is_multicast
            or cand.is_reserved
            or cand.is_unspecified
            or not cand.is_global
        ):
            return f"Non-global IP blocked ({cand})"

    return None


def _validate_url_syntax(raw_url: str) -> Tuple[Optional[str], Optional[str], int, Optional[str]]:
    """
    Validate scheme, control chars, hostname, and port before any DNS or socket use.
    Returns (ascii_host, display_host, port, error_reason).
    """
    if not raw_url or any(ord(ch) < 32 for ch in raw_url) or any(ch.isspace() for ch in raw_url):
        return None, None, 0, "Malformed URL or control characters detected"

    try:
        parsed = urlparse(raw_url)
    except ValueError:
        return None, None, 0, "Malformed URL syntax"

    scheme = (parsed.scheme or "").lower()
    if scheme not in _ALLOWED_SCHEMES:
        return None, None, 0, f"Unsupported URL scheme '{scheme or 'none'}'"

    raw_host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not raw_host:
        return None, None, 0, "URL has no target hostname"

    try:
        explicit_port = parsed.port
    except ValueError:
        return None, None, 0, "URL specifies an invalid port"
    if explicit_port is not None and not (1 <= explicit_port <= 65535):
        return None, None, 0, f"Invalid port {explicit_port}"

    port = explicit_port or (443 if scheme == "https" else 80)

    if raw_host in _BLOCKED_INTERNAL_HOSTS or any(
        raw_host.endswith(suffix) for suffix in _BLOCKED_HOST_SUFFIXES
    ):
        return None, None, 0, f"Blocked internal/metadata hostname ({raw_host})"

    ip_obj = _is_raw_ip(raw_host)
    if ip_obj is not None:
        block_reason = _check_ip_public(raw_host)
        if block_reason:
            return None, None, 0, block_reason
        return str(ip_obj), str(ip_obj), port, None

    try:
        ascii_host = idna.encode(raw_host).decode("ascii").lower()
    except Exception:
        return None, None, 0, f"Invalid IDN hostname ({raw_host})"

    if ascii_host in _BLOCKED_INTERNAL_HOSTS or any(
        ascii_host.endswith(suffix) for suffix in _BLOCKED_HOST_SUFFIXES
    ):
        return None, None, 0, f"Blocked internal/metadata hostname ({ascii_host})"

    return ascii_host, raw_host, port, None


async def _resolve_host_ips(host: str, port: int) -> List[str]:
    """Resolve both DNS A (IPv4) and AAAA (IPv6) records asynchronously."""
    literal = _is_raw_ip(host)
    if literal is not None:
        return [str(literal)]

    infos = await asyncio.to_thread(
        socket.getaddrinfo,
        host,
        port,
        socket.AF_UNSPEC,
        socket.SOCK_STREAM,
    )
    ips: List[str] = []
    seen: Set[str] = set()
    for _family, _socktype, _proto, _canonname, sockaddr in infos:
        if not sockaddr:
            continue
        ip_str = str(sockaddr[0]).strip()
        if ip_str and ip_str not in seen:
            seen.add(ip_str)
            ips.append(ip_str)
    return ips


DnsResolver = Callable[[str, int], Awaitable[List[str]]]


async def _validate_and_resolve_destination(
    raw_url: str,
    dns_resolver: Optional[DnsResolver] = None,
) -> Tuple[Optional[str], int, Optional[str], List[str], Optional[str]]:
    """
    Validate URL syntax + resolve A/AAAA records + ensure every resolved IP is public.
    Returns (ascii_host, port, netloc_host_header, validated_ips, block_reason).
    """
    ascii_host, _display_host, port, syntax_err = _validate_url_syntax(raw_url)
    if syntax_err or not ascii_host:
        return None, 0, None, [], syntax_err or "Invalid URL"

    resolver = dns_resolver or _resolve_host_ips
    try:
        resolved_ips = await resolver(ascii_host, port)
    except Exception as exc:
        return ascii_host, port, None, [], f"DNS resolution failed ({type(exc).__name__})"

    if not resolved_ips:
        return ascii_host, port, None, [], "DNS resolution returned no IP addresses"

    for ip_str in resolved_ips:
        ip_err = _check_ip_public(ip_str)
        if ip_err:
            return ascii_host, port, None, [], ip_err

    parsed = urlparse(raw_url)
    host_header = parsed.netloc
    return ascii_host, port, host_header, resolved_ips, None


def _extract_peer_ip_from_response(resp: httpx.Response) -> Optional[str]:
    """Extract actual connected destination IP from httpx/httpcore extensions when present."""
    ext = getattr(resp, "extensions", None) or {}
    remote_ip = ext.get("remote_ip")
    if remote_ip:
        return str(remote_ip).strip()

    stream = ext.get("network_stream")
    if stream is not None and hasattr(stream, "get_extra_info"):
        for info_key in ("server_addr", "peername"):
            try:
                peer = stream.get_extra_info(info_key)
                if isinstance(peer, tuple) and len(peer) >= 1 and peer[0]:
                    return str(peer[0]).strip()
            except Exception:
                continue
    return None


def _build_pinned_ip_request_target(
    url: str,
    pinned_ip: str,
    ascii_host: str,
    host_header: str,
) -> Tuple[str, Dict[str, str], Dict[str, Any]]:
    """
    Rewrite socket connect URL to the exact pre-validated public IP while preserving
    HTTP Host header and TLS SNI hostname, preventing DNS rebinding TOCTOU.
    """
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    port_suffix = f":{parsed.port}" if parsed.port else ""
    ip_host = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
    pinned_url = urlunparse(
        (
            scheme,
            f"{ip_host}{port_suffix}",
            parsed.path or "/",
            parsed.params,
            parsed.query,
            "",
        )
    )
    headers = {
        "User-Agent": MOBILE_USER_AGENT,
        "Host": host_header or ascii_host,
    }
    extensions: Dict[str, Any] = {}
    if scheme == "https" and _is_raw_ip(ascii_host) is None:
        extensions["sni_hostname"] = ascii_host
    return pinned_url, headers, extensions


def _is_mock_client(client: httpx.AsyncClient) -> bool:
    return isinstance(getattr(client, "_transport", None), httpx.MockTransport)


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
    *,
    probe_blocked: bool = False,
) -> Dict[str, Any]:
    """Query free abuse.ch URLhaus API (optional auth key) for known malware URLs."""
    if os.getenv("ENABLE_URLHAUS_CHECK", "true").strip().lower() in ("0", "false", "no"):
        return {"checked": False, "status": "disabled", "malicious": False, "tags": []}

    if probe_blocked:
        return {"checked": False, "status": "skipped_blocked", "malicious": False, "tags": []}

    parsed = urlparse(final_url)
    host = (parsed.hostname or "").strip().lower()
    ip_obj = _is_raw_ip(host)
    if (ip_obj and _check_ip_public(host)) or host in _BLOCKED_INTERNAL_HOSTS:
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
            follow_redirects=False,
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
    dns_resolver: Optional[DnsResolver] = None,
) -> Dict[str, Any]:
    """
    Safely resolve redirects hop-by-hop (follow_redirects=False) with strict scheme/host
    checks, A/AAAA public-IP validation, pinned-IP anti-DNS-rebinding requests, peer-IP
    verification, loop detection, and strict hop/timeout budgets.
    """
    chain: List[str] = [url]
    visited: Set[str] = {url}
    current_url = url
    headers_info: Dict[str, str] = {}
    had_redirect_at_masking = False
    redirect_at_userinfo: Optional[str] = None
    redirect_loop = False
    excessive_hops = False
    blocked_reason: Optional[str] = None
    last_error: Optional[str] = None

    started_at = time.monotonic()
    is_mock = _is_mock_client(client)

    for hop in range(MAX_REDIRECT_HOPS + 1):
        elapsed = time.monotonic() - started_at
        if elapsed >= TOTAL_PROBE_TIMEOUT_SECONDS:
            last_error = "Probe timeout budget exceeded"
            break

        ascii_host, port, host_header, validated_ips, block_reason = (
            await _validate_and_resolve_destination(current_url, dns_resolver=dns_resolver)
        )
        if block_reason or not validated_ips:
            blocked_reason = block_reason or "Destination validation failed"
            logger.warning("SSRF guard blocked URL probe at hop %d: %s", hop, blocked_reason)
            break

        try:
            remaining_timeout = max(0.5, min(HEAD_TIMEOUT_SECONDS, TOTAL_PROBE_TIMEOUT_SECONDS - elapsed))
            if is_mock:
                resp = await client.head(
                    current_url,
                    follow_redirects=False,
                    timeout=remaining_timeout,
                    headers={"User-Agent": MOBILE_USER_AGENT},
                )
            else:
                pinned_url, req_headers, extensions = _build_pinned_ip_request_target(
                    current_url,
                    validated_ips[0],
                    ascii_host or "",
                    host_header or "",
                )
                resp = await client.head(
                    pinned_url,
                    follow_redirects=False,
                    timeout=remaining_timeout,
                    headers=req_headers,
                    extensions=extensions or None,
                )
        except Exception as exc:
            last_error = type(exc).__name__
            break

        # Verify actual socket peer IP (if available) to prevent post-connect DNS rebinding
        peer_ip = _extract_peer_ip_from_response(resp)
        if peer_ip is not None:
            peer_err = _check_ip_public(peer_ip)
            normalized_peer = str(_is_raw_ip(peer_ip) or peer_ip)
            allowed_norm = {str(_is_raw_ip(x) or x) for x in validated_ips}
            if peer_err or normalized_peer not in allowed_norm:
                blocked_reason = peer_err or f"Connected peer IP mismatch (DNS rebinding guard: {peer_ip})"
                logger.warning("Blocked mismatched/non-public connected peer IP: %s", blocked_reason)
                break

        headers_info = {
            "contentType": str(resp.headers.get("content-type") or "").lower(),
            "contentDisposition": str(resp.headers.get("content-disposition") or "").lower(),
        }

        if resp.status_code not in _REDIRECT_STATUS_CODES:
            break

        raw_location = resp.headers.get("location")
        if not raw_location or not raw_location.strip():
            blocked_reason = f"Malformed redirect ({resp.status_code} missing Location header)"
            break

        cleaned_location = raw_location.strip()
        if any(ord(ch) < 32 for ch in cleaned_location):
            blocked_reason = "Malformed redirect Location header (control characters)"
            break

        # Validate scheme-bearing redirect targets or safely join relative paths
        next_candidate = urljoin(current_url, cleaned_location)
        stripped_next, next_had_at, next_userinfo = strip_credential_prefix(next_candidate)
        if next_had_at:
            had_redirect_at_masking = True
            redirect_at_userinfo = next_userinfo

        if hop >= MAX_REDIRECT_HOPS:
            excessive_hops = True
            blocked_reason = f"Excessive redirect hops (exceeded limit of {MAX_REDIRECT_HOPS})"
            break

        if stripped_next in visited:
            redirect_loop = True
            blocked_reason = "Redirect loop detected"
            break

        visited.add(stripped_next)
        chain.append(stripped_next)
        current_url = stripped_next

    return {
        "finalUrl": chain[-1],
        "redirectChain": chain,
        "headersInfo": headers_info,
        "probeBlocked": blocked_reason is not None,
        "probeBlockReason": blocked_reason,
        "redirectLoop": redirect_loop,
        "excessiveHops": excessive_hops,
        "lastError": last_error,
        "hadRedirectAtMasking": had_redirect_at_masking,
        "redirectAtUserinfo": redirect_at_userinfo,
    }


def _analyze_url_flags(
    original_url: str,
    final_url: str,
    redirect_chain: List[str],
    headers_info: Dict[str, str],
    urlhaus_info: Dict[str, Any],
    had_at_masking: bool = False,
    at_userinfo: Optional[str] = None,
    probe_blocked: bool = False,
    probe_block_reason: Optional[str] = None,
    redirect_loop: bool = False,
    excessive_hops: bool = False,
) -> Dict[str, Any]:
    """Inspect original + final destination URL for credential masking, SSRF signals, Punycode, redirects, binaries, IPs, TLDs, and impersonation."""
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

    if probe_blocked and probe_block_reason:
        if redirect_loop:
            flags.append("Suspicious redirect loop detected and halted")
            security_flags.append("Redirect loop")
        elif excessive_hops:
            flags.append(f"Excessive redirect chain stopped (exceeded {MAX_REDIRECT_HOPS} hops)")
            security_flags.append("Excessive redirects")
        elif "DNS resolution failed" not in probe_block_reason:
            flags.append(f"Unsafe network destination blocked: {probe_block_reason}")
            security_flags.append("Unsafe/private destination")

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
        "probeBlocked": probe_blocked,
        "probeBlockReason": probe_block_reason,
    }


async def inspect_urls_in_text(
    text: str,
    http_client: Optional[httpx.AsyncClient] = None,
    dns_resolver: Optional[DnsResolver] = None,
) -> List[Dict[str, Any]]:
    """
    Extract all URLs from text, strip @ credential-masking prefixes, decode Punycode/IDN,
    resolve up to MAX_REDIRECT_HOPS manually with DNS A/AAAA & anti-rebinding validation
    (no automatic redirects), inspect flags, and check URLhaus.
    """
    urls, binaries = extract_urls_from_text(text)
    results: List[Dict[str, Any]] = []

    if urls:
        owns_client = http_client is None
        client = http_client or httpx.AsyncClient(
            follow_redirects=False,
            timeout=HEAD_TIMEOUT_SECONDS,
            headers={"User-Agent": MOBILE_USER_AGENT},
        )
        try:
            for raw_url in urls[:5]:
                stripped_url, had_at, at_userinfo = strip_credential_prefix(raw_url)
                probe = await _resolve_head_chain(
                    stripped_url, client, dns_resolver=dns_resolver
                )
                final_stripped, final_had_at, final_userinfo = strip_credential_prefix(
                    probe["finalUrl"]
                )
                chain = list(probe["redirectChain"])
                if had_at and chain and chain[0] != raw_url:
                    chain = [raw_url] + chain

                urlhaus_info = await _check_urlhaus(
                    final_stripped,
                    client,
                    probe_blocked=bool(probe["probeBlocked"]),
                )
                results.append(
                    _analyze_url_flags(
                        original_url=raw_url,
                        final_url=final_stripped,
                        redirect_chain=chain,
                        headers_info=probe["headersInfo"],
                        urlhaus_info=urlhaus_info,
                        had_at_masking=had_at or final_had_at or bool(probe["hadRedirectAtMasking"]),
                        at_userinfo=at_userinfo or final_userinfo or probe["redirectAtUserinfo"],
                        probe_blocked=bool(probe["probeBlocked"]),
                        probe_block_reason=probe["probeBlockReason"],
                        redirect_loop=bool(probe["redirectLoop"]),
                        excessive_hops=bool(probe["excessiveHops"]),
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
