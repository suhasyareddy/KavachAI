import asyncio
import hashlib
import ipaddress
import logging
import os
import time
from threading import Lock
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from database import consume_rate_limit


logger = logging.getLogger("kavachai.security")

_MEMORY_LOCK = Lock()
_MEMORY_BUCKETS: Dict[str, Tuple[float, int]] = {}


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return max(minimum, int(raw))
    except ValueError:
        return default


def get_input_limits() -> Dict[str, int]:
    """Read configurable input validation bounds from environment variables."""
    return {
        "max_text_chars": _env_int("MAX_TEXT_SCAN_CHARS", 8000),
        "max_chat_chars": _env_int("MAX_CHAT_MESSAGE_CHARS", 2000),
        "max_chat_history": _env_int("MAX_CHAT_HISTORY_ITEMS", 12),
        "max_tts_chars": _env_int("MAX_TTS_CHARS", 2000),
        "max_email_chars": _env_int("MAX_DARKWEB_EMAIL_CHARS", 254),
        "max_password_chars": _env_int("MAX_DARKWEB_PASSWORD_CHARS", 512),
        "max_sos_phone_chars": _env_int("MAX_SOS_PHONE_CHARS", 24),
        "max_sos_user_name_chars": _env_int("MAX_SOS_USER_NAME_CHARS", 80),
        "max_sos_scam_type_chars": _env_int("MAX_SOS_SCAM_TYPE_CHARS", 100),
        "max_phone_chars": _env_int("MAX_CALLER_PHONE_CHARS", 32),
        "max_sender_chars": _env_int("MAX_BANK_SENDER_CHARS", 32),
    }


def _parse_trusted_proxy_networks() -> List[ipaddress._BaseNetwork]:
    raw = os.getenv("TRUSTED_PROXIES", "").strip()
    nets: List[ipaddress._BaseNetwork] = []
    for entry in raw.split(","):
        token = entry.strip()
        if not token:
            continue
        try:
            nets.append(ipaddress.ip_network(token, strict=False))
        except ValueError:
            logger.warning("Ignoring invalid TRUSTED_PROXIES entry: %s", token)
    return nets


def _parse_ip(raw_ip: Optional[str]) -> Optional[ipaddress._BaseAddress]:
    cleaned = (raw_ip or "").strip().strip("[]")
    if "%" in cleaned:
        cleaned = cleaned.split("%", 1)[0]
    if not cleaned:
        return None
    try:
        return ipaddress.ip_address(cleaned)
    except ValueError:
        return None


def _ip_in_networks(
    ip_obj: Optional[ipaddress._BaseAddress],
    networks: List[ipaddress._BaseNetwork],
) -> bool:
    if ip_obj is None:
        return False
    return any(ip_obj in net for net in networks)


def extract_client_ip(request: Request) -> str:
    """
    Safely resolve client IP for rate limiting:
    - If direct peer is NOT in TRUSTED_PROXIES, ignore X-Forwarded-For / X-Real-IP completely
      (prevents trivial header spoofing by clients).
    - If direct peer IS in TRUSTED_PROXIES, walk X-Forwarded-For from right to left skipping
      known trusted proxies and pick the rightmost valid untrusted client IP.
    """
    direct_host = request.client.host if request.client else ""
    direct_ip = _parse_ip(direct_host)
    trusted_nets = _parse_trusted_proxy_networks()

    if not trusted_nets or not _ip_in_networks(direct_ip, trusted_nets):
        return str(direct_ip) if direct_ip else (direct_host or "unknown")

    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        hops = [part.strip() for part in xff.split(",") if part.strip()]
        for hop in reversed(hops):
            hop_ip = _parse_ip(hop)
            if hop_ip is None:
                # Malformed forwarded chain -> fall back safely to direct peer
                break
            if not _ip_in_networks(hop_ip, trusted_nets):
                return str(hop_ip)

    x_real = _parse_ip(request.headers.get("x-real-ip", ""))
    if x_real is not None and not _ip_in_networks(x_real, trusted_nets):
        return str(x_real)

    return str(direct_ip) if direct_ip else "unknown"


def _consume_memory_fallback(bucket_key: str, limit: int, window_seconds: int) -> Dict[str, int | bool]:
    now = time.monotonic()
    with _MEMORY_LOCK:
        start, cnt = _MEMORY_BUCKETS.get(bucket_key, (now, 0))
        if now - start >= window_seconds:
            start = now
            cnt = 1
        else:
            cnt += 1
        _MEMORY_BUCKETS[bucket_key] = (start, cnt)
        if len(_MEMORY_BUCKETS) > 4096:
            expired = [k for k, (s, _) in _MEMORY_BUCKETS.items() if now - s >= window_seconds]
            for k in expired[:1024]:
                _MEMORY_BUCKETS.pop(k, None)
    retry_after = max(1, int(window_seconds - (now - start)))
    return {
        "allowed": cnt <= limit,
        "count": cnt,
        "limit": limit,
        "remaining": max(0, limit - cnt),
        "retryAfter": retry_after,
    }


def _rate_limit_config(scope: str) -> Tuple[int, int]:
    window_seconds = _env_int("RATE_LIMIT_WINDOW_SECONDS", 60)
    scope_defaults = {
        "scan": _env_int("RATE_LIMIT_SCAN_MAX", 20),
        "chat": _env_int("RATE_LIMIT_CHAT_MAX", 25),
        "tts": _env_int("RATE_LIMIT_TTS_MAX", 20),
        "darkweb": _env_int("RATE_LIMIT_DARKWEB_MAX", 10),
        "sos": _env_int("RATE_LIMIT_SOS_MAX", 5),
    }
    return scope_defaults.get(scope, 20), window_seconds


def build_rate_limit_dependency(scope: str):
    """Create a FastAPI dependency enforcing shared multi-worker rate limits per client & scope."""

    async def _enforce_rate_limit(request: Request, response: Response) -> None:
        if os.getenv("RATE_LIMIT_ENABLED", "true").strip().lower() in ("0", "false", "no"):
            return

        limit, window_seconds = _rate_limit_config(scope)
        client_ip = extract_client_ip(request)
        digest = hashlib.sha256(f"kavach-rl-v1:{scope}:{client_ip}".encode("utf-8")).hexdigest()[:48]
        bucket_key = f"{scope}:{digest}"

        try:
            verdict = await asyncio.to_thread(
                consume_rate_limit, bucket_key, limit, window_seconds
            )
        except SQLAlchemyError as exc:
            logger.warning(
                "Shared rate-limit store unavailable (%s); using process fallback.",
                type(exc).__name__,
            )
            verdict = _consume_memory_fallback(bucket_key, limit, window_seconds)
        except Exception as exc:
            logger.warning("Unexpected rate-limit error (%s); using process fallback.", type(exc).__name__)
            verdict = _consume_memory_fallback(bucket_key, limit, window_seconds)

        response.headers["X-RateLimit-Limit"] = str(verdict["limit"])
        response.headers["X-RateLimit-Remaining"] = str(verdict["remaining"])

        if not verdict["allowed"]:
            raise HTTPException(
                status_code=429,
                detail="Too many requests from your connection. Please wait a moment before trying again.",
                headers={
                    "Retry-After": str(verdict["retryAfter"]),
                    "X-RateLimit-Limit": str(verdict["limit"]),
                    "X-RateLimit-Remaining": "0",
                },
            )

    return _enforce_rate_limit
