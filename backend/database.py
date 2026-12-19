import hashlib
import hmac
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Literal, Optional

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Engine,
    Index,
    Integer,
    String,
    case,
    create_engine,
    event,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import QueuePool
from sqlalchemy.types import TypeDecorator


logger = logging.getLogger("kavachai.database")

DB_PATH = Path(__file__).resolve().parent / "scam_stats.db"
ScanType = Literal["text", "url", "image", "audio", "call", "apk"]
RiskLevel = Literal["SAFE", "CAUTION", "HIGH_RISK"]

_VALID_SCAN_TYPES = ("text", "url", "image", "audio", "call", "apk")
_VALID_RISK_LEVELS = ("SAFE", "CAUTION", "HIGH_RISK")

_ENGINE_LOCK = Lock()
_ENGINE_CACHE: Dict[str, Engine] = {}
_TEST_DATABASE_URL: Optional[str] = None


class UTCDateTime(TypeDecorator):
    """
    Stores native timezone-aware TIMESTAMPTZ on PostgreSQL and canonical
    UTC ISO-8601 strings ('YYYY-MM-DDTHH:MM:SSZ') on SQLite, while parsing
    both legacy SQLite strings and native datetimes cleanly.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(String(32))
        return dialect.type_descriptor(DateTime(timezone=True))

    def process_bind_param(self, value: Optional[datetime], dialect):
        if value is None:
            return None
        if isinstance(value, str):
            dt = _parse_utc_timestamp(value)
        elif value.tzinfo is None:
            dt = value.replace(tzinfo=timezone.utc)
        else:
            dt = value.astimezone(timezone.utc)

        if dialect.name == "sqlite":
            return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        return dt

    def process_result_value(self, value: Any, dialect) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        return _parse_utc_timestamp(str(value))


def _parse_utc_timestamp(raw: str) -> datetime:
    cleaned = (raw or "").strip()
    if cleaned.endswith("Z"):
        cleaned = f"{cleaned[:-1]}+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
    except ValueError:
        for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                dt = datetime.strptime(cleaned, fmt)
                break
            except ValueError:
                dt = None  # type: ignore[assignment]
        if dt is None:
            return datetime.now(timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_iso_utc(dt: datetime) -> str:
    normalized = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
    return normalized.strftime("%Y-%m-%dT%H:%M:%SZ")


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 declarative base for KavachAI anonymized telemetry tables."""


_PKInt = BigInteger().with_variant(Integer, "sqlite")


class ScanLog(Base):
    __tablename__ = "scan_logs"
    __table_args__ = (
        CheckConstraint(
            "scan_type IN ('text', 'url', 'image', 'audio', 'call', 'apk')",
            name="ck_scan_logs_scan_type",
        ),
        CheckConstraint(
            "risk_level IN ('SAFE', 'CAUTION', 'HIGH_RISK')",
            name="ck_scan_logs_risk_level",
        ),
        Index("idx_scan_logs_ts", "timestamp"),
    )

    id: Mapped[int] = mapped_column(_PKInt, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    scan_type: Mapped[str] = mapped_column(String(16), nullable=False)
    scam_category: Mapped[str] = mapped_column(String(120), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)


class SosAlert(Base):
    __tablename__ = "sos_alerts"
    __table_args__ = (
        CheckConstraint(
            "delivery_status IN ('sent', 'fallback')",
            name="ck_sos_alerts_delivery_status",
        ),
        Index("idx_sos_alerts_ts", "timestamp"),
    )

    id: Mapped[int] = mapped_column(_PKInt, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    scam_type: Mapped[str] = mapped_column(String(80), nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(16), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False)


class ReportedNumber(Base):
    __tablename__ = "reported_numbers"

    phone_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_number: Mapped[str] = mapped_column(String(40), nullable=False)
    report_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0"), default=0
    )
    last_scam_type: Mapped[str] = mapped_column(
        String(100), nullable=False, default="Spam / Fraud Call"
    )
    country_code: Mapped[str] = mapped_column(String(12), nullable=False, default="")
    region: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    last_reported_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)


class RateLimitBucket(Base):
    """Shared cross-worker rate-limit counters stored cleanly in PostgreSQL or SQLite."""

    __tablename__ = "rate_limit_buckets"
    __table_args__ = (Index("idx_rate_limit_window_start", "window_start"),)

    bucket_key: Mapped[str] = mapped_column(String(96), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    request_count: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1"), default=1
    )


def normalize_database_url(raw_url: str) -> str:
    """Normalize Postgres/SQLite connection strings to SQLAlchemy 2.0 + psycopg drivers."""
    cleaned = (raw_url or "").strip()
    if cleaned.startswith("postgres://"):
        return f"postgresql+psycopg://{cleaned[len('postgres://'):]}"
    if cleaned.startswith("postgresql://"):
        return f"postgresql+psycopg://{cleaned[len('postgresql://'):]}"
    return cleaned


def get_database_url(db_path: Optional[Path] = None) -> str:
    """Resolve active SQLAlchemy database URL (explicit non-default db_path -> test override -> DATABASE_URL -> SQLite fallback)."""
    resolved_default = DB_PATH.resolve()
    if db_path is not None:
        resolved_arg = Path(db_path).resolve()
        if not (_TEST_DATABASE_URL and resolved_arg == resolved_default):
            return f"sqlite:///{resolved_arg}"
    if _TEST_DATABASE_URL:
        return normalize_database_url(_TEST_DATABASE_URL)
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        return normalize_database_url(env_url)
    return f"sqlite:///{resolved_default}"


def set_test_database_url(url: Optional[str]) -> None:
    """Override active database URL cleanly for isolated tests."""
    global _TEST_DATABASE_URL
    with _ENGINE_LOCK:
        _TEST_DATABASE_URL = url.strip() if url else None


def clear_test_database_url() -> None:
    """Clear any active test database override and dispose test engines."""
    global _TEST_DATABASE_URL
    with _ENGINE_LOCK:
        _TEST_DATABASE_URL = None
        for key, eng in list(_ENGINE_CACHE.items()):
            if key != get_database_url():
                eng.dispose()
                _ENGINE_CACHE.pop(key, None)


def dispose_all_engines() -> None:
    """Dispose all cached SQLAlchemy engines (useful in tests and graceful shutdown)."""
    with _ENGINE_LOCK:
        for eng in _ENGINE_CACHE.values():
            eng.dispose()
        _ENGINE_CACHE.clear()


def _sqlite_pragma_on_connect(dbapi_conn, connection_record) -> None:
    cursor = dbapi_conn.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=15000")
        # In-memory SQLite returns 'memory' and does not need WAL
        mode_row = cursor.execute("PRAGMA journal_mode").fetchone()
        if mode_row and str(mode_row[0]).lower() not in ("memory", "wal"):
            cursor.execute("PRAGMA journal_mode=WAL")
    except Exception:
        pass
    finally:
        cursor.close()


def _create_configured_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        eng = create_engine(
            url,
            connect_args={"check_same_thread": False, "timeout": 15},
            pool_pre_ping=True,
            future=True,
        )
        event.listen(eng, "connect", _sqlite_pragma_on_connect)
        return eng

    pool_size = max(1, int(os.getenv("DB_POOL_SIZE", "5")))
    max_overflow = max(0, int(os.getenv("DB_MAX_OVERFLOW", "10")))
    pool_recycle = max(60, int(os.getenv("DB_POOL_RECYCLE", "1800")))
    return create_engine(
        url,
        poolclass=QueuePool,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_recycle=pool_recycle,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
        future=True,
    )


def get_engine(db_path: Optional[Path] = None, database_url: Optional[str] = None) -> Engine:
    """Return a pooled cached SQLAlchemy Engine for the resolved database URL."""
    url = normalize_database_url(database_url) if database_url else get_database_url(db_path)
    with _ENGINE_LOCK:
        cached = _ENGINE_CACHE.get(url)
        if cached is None:
            cached = _create_configured_engine(url)
            _ENGINE_CACHE[url] = cached
        return cached


def hash_phone_key(normalized_number: str) -> str:
    """
    Convert a normalized caller phone number into a fixed-length SHA-256 / HMAC-SHA256
    digest so reported_numbers never persists raw caller phone numbers.
    """
    clean = (normalized_number or "").strip()
    if not clean:
        return ""
    # Preserve idempotency if already hashed (64 lower hex chars)
    if len(clean) == 64 and all(c in "0123456789abcdef" for c in clean):
        return clean
    secret = os.getenv("PHONE_HASH_SECRET", "").strip()
    if secret:
        return hmac.new(secret.encode("utf-8"), clean.encode("utf-8"), hashlib.sha256).hexdigest()
    return hashlib.sha256(f"kavachai-reported-v1:{clean}".encode("utf-8")).hexdigest()


def mask_display_number(raw_number: str) -> str:
    """Mask middle digits of a caller number so at most country prefix + last 4 digits remain."""
    clean = (raw_number or "").strip()
    if not clean:
        return "****"
    digits = "".join(ch for ch in clean if ch.isdigit())
    if len(digits) <= 4:
        return "*" * len(digits)
    prefix = ""
    if clean.startswith("+91") and len(digits) >= 12:
        prefix = "+91 "
    elif clean.startswith("+") and len(digits) > 4:
        cc_len = max(1, min(3, len(digits) - 10 if len(digits) > 10 else 2))
        prefix = f"+{digits[:cc_len]} "
    masked_len = max(4, len(digits) - len(prefix.replace("+", "").strip()) - 4)
    return f"{prefix}{'*' * masked_len}{digits[-4:]}"[:40]


def _migrate_legacy_sqlite_scan_logs(engine: Engine) -> None:
    """Upgrade legacy SQLite scan_logs table lacking 'call' in its CHECK constraint."""
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as conn:
        row = conn.execute(
            text("SELECT sql FROM sqlite_master WHERE type='table' AND name='scan_logs'")
        ).fetchone()
        if row and row[0] and "'call'" not in str(row[0]):
            conn.execute(text("ALTER TABLE scan_logs RENAME TO scan_logs_legacy"))
            ScanLog.__table__.create(bind=conn)
            conn.execute(
                text(
                    "INSERT INTO scan_logs (id, timestamp, scan_type, scam_category, risk_level) "
                    "SELECT id, timestamp, scan_type, scam_category, risk_level FROM scan_logs_legacy"
                )
            )
            conn.execute(text("DROP TABLE scan_logs_legacy"))


def init_db(db_path: Optional[Path] = None, seed: Optional[bool] = None) -> None:
    """
    Create anonymized database tables and indexes safely without auto-seeding demo rows.
    Demo starter records are inserted ONLY when ENABLE_DB_SEED=true or seed=True.
    """
    engine = get_engine(db_path=db_path)
    _migrate_legacy_sqlite_scan_logs(engine)
    Base.metadata.create_all(bind=engine)

    should_seed = (
        seed
        if seed is not None
        else os.getenv("ENABLE_DB_SEED", "false").strip().lower() in ("1", "true", "yes")
    )
    if should_seed:
        seed_sample_data(db_path=db_path)


def seed_sample_data(db_path: Optional[Path] = None) -> int:
    """
    Optionally insert illustrative sample records into scan_logs ONLY if empty.
    Never called automatically unless ENABLE_DB_SEED=true or called explicitly.
    """
    engine = get_engine(db_path=db_path)
    now = datetime.now(timezone.utc)
    sample_rows = [
        {"timestamp": now - timedelta(days=5, hours=3), "scan_type": "text", "scam_category": "Sample: Digital Arrest (Fake CBI / Police)", "risk_level": "HIGH_RISK"},
        {"timestamp": now - timedelta(days=5, hours=1), "scan_type": "url", "scam_category": "Sample: Fake BESCOM / Utility Bill", "risk_level": "HIGH_RISK"},
        {"timestamp": now - timedelta(days=4, hours=5), "scan_type": "text", "scam_category": "Sample: Normal Message", "risk_level": "SAFE"},
        {"timestamp": now - timedelta(days=4, hours=2), "scan_type": "apk", "scam_category": "Sample: Malicious Trojan APK", "risk_level": "HIGH_RISK"},
        {"timestamp": now - timedelta(days=3, hours=6), "scan_type": "audio", "scam_category": "Sample: Courier Impersonation Call", "risk_level": "HIGH_RISK"},
        {"timestamp": now - timedelta(days=3, hours=2), "scan_type": "url", "scam_category": "Sample: Promotional Redirect Link", "risk_level": "CAUTION"},
        {"timestamp": now - timedelta(days=2, hours=4), "scan_type": "image", "scam_category": "Sample: Fake Arrest Warrant Screenshot", "risk_level": "HIGH_RISK"},
    ]
    with engine.begin() as conn:
        existing = conn.execute(select(func.count()).select_from(ScanLog)).scalar_one()
        if existing > 0:
            return 0
        conn.execute(ScanLog.__table__.insert(), sample_rows)
        return len(sample_rows)


def check_db_health(db_path: Optional[Path] = None) -> Dict[str, str]:
    """Run a lightweight connectivity check without exposing credentials or connection strings."""
    try:
        engine = get_engine(db_path=db_path)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "dialect": engine.dialect.name}
    except Exception as exc:
        logger.error("Database readiness check failed: %s", type(exc).__name__)
        return {"status": "error", "dialect": "unavailable"}


def infer_text_or_url_type(raw_text: str) -> ScanType:
    """Classify a text submission as 'url' if it contains web links, otherwise 'text'."""
    lower = (raw_text or "").lower()
    if "http://" in lower or "https://" in lower or "www." in lower:
        return "url"
    return "text"


def _normalize_scan_values(
    scan_type: ScanType, scam_category: str, risk_level: RiskLevel
) -> Dict[str, Any]:
    normalized_type = scan_type if scan_type in _VALID_SCAN_TYPES else "text"
    normalized_risk = risk_level if risk_level in _VALID_RISK_LEVELS else "CAUTION"
    clean_category = (scam_category or "AI Threat Analysis").strip()[:120]
    return {
        "timestamp": datetime.now(timezone.utc),
        "scan_type": normalized_type,
        "scam_category": clean_category,
        "risk_level": normalized_risk,
    }


def log_scan_metadata(
    scan_type: ScanType,
    scam_category: str,
    risk_level: RiskLevel,
    db_path: Optional[Path] = None,
) -> None:
    """
    Persist ONLY anonymized scan metadata (timestamp, scan_type, scam_category, risk_level).
    Never stores raw messages, filenames, transcripts, OCR text, or personal user info.
    """
    engine = get_engine(db_path=db_path)
    row_data = _normalize_scan_values(scan_type, scam_category, risk_level)
    with engine.begin() as conn:
        conn.execute(ScanLog.__table__.insert().values(**row_data))


def log_sos_alert(
    scam_type: str,
    delivery_status: str = "fallback",
    language: str = "en",
    db_path: Optional[Path] = None,
) -> None:
    """
    Atomically persist an anonymized SOS alert trigger and corresponding HIGH_RISK
    telemetry event in a single transaction (never stores phone numbers or names).
    """
    clean_scam = (scam_type or "Suspected Cyber Scam").strip()[:80]
    clean_status = "sent" if delivery_status == "sent" else "fallback"
    clean_lang = (language or "en").strip().lower()[:16]
    now = datetime.now(timezone.utc)
    sos_category = f"SOS Alert: {clean_scam}"[:120]

    engine = get_engine(db_path=db_path)
    with engine.begin() as conn:
        conn.execute(
            SosAlert.__table__.insert().values(
                timestamp=now,
                scam_type=clean_scam,
                delivery_status=clean_status,
                language=clean_lang,
            )
        )
        conn.execute(
            ScanLog.__table__.insert().values(
                timestamp=now,
                scan_type="text",
                scam_category=sos_category,
                risk_level="HIGH_RISK",
            )
        )


def get_chartjs_stats(db_path: Optional[Path] = None) -> Dict[str, Any]:
    """Query anonymized aggregates across SQLite or PostgreSQL and format for Chart.js."""
    engine = get_engine(db_path=db_path)
    ordered_types: List[str] = list(_VALID_SCAN_TYPES)

    today_utc = datetime.now(timezone.utc).date()
    day_keys = [(today_utc - timedelta(days=offset)).isoformat() for offset in range(6, -1, -1)]
    cutoff_dt = datetime(
        *(int(p) for p in day_keys[0].split("-")),
        0,
        0,
        0,
        tzinfo=timezone.utc,
    )
    trend_map: Dict[str, Dict[str, int]] = {
        day: {"HIGH_RISK": 0, "CAUTION": 0, "SAFE": 0} for day in day_keys
    }

    with engine.connect() as conn:
        total_scans = int(
            conn.execute(select(func.count()).select_from(ScanLog)).scalar_one()
        )

        risk_rows = conn.execute(
            select(ScanLog.risk_level, func.count().label("cnt")).group_by(ScanLog.risk_level)
        ).all()
        risk_map = {str(r[0]): int(r[1]) for r in risk_rows}
        high_cnt = risk_map.get("HIGH_RISK", 0)
        caution_cnt = risk_map.get("CAUTION", 0)
        safe_cnt = risk_map.get("SAFE", 0)

        type_rows = conn.execute(
            select(ScanLog.scan_type, func.count().label("cnt")).group_by(ScanLog.scan_type)
        ).all()
        type_map = {str(r[0]): int(r[1]) for r in type_rows}
        type_counts = [type_map.get(t, 0) for t in ordered_types]

        cat_rows = conn.execute(
            select(ScanLog.scam_category, func.count().label("cnt"))
            .group_by(ScanLog.scam_category)
            .order_by(func.count().desc(), ScanLog.scam_category.asc())
            .limit(6)
        ).all()
        cat_labels = [str(r[0]) for r in cat_rows]
        cat_counts = [int(r[1]) for r in cat_rows]

        # Fetch last 7 UTC days timestamps and aggregate safely in Python for SQLite/PostgreSQL parity
        trend_rows = conn.execute(
            select(ScanLog.timestamp, ScanLog.risk_level).where(ScanLog.timestamp >= cutoff_dt)
        ).all()
        for ts_val, risk_val in trend_rows:
            dt = ts_val if isinstance(ts_val, datetime) else _parse_utc_timestamp(str(ts_val))
            day_str = dt.astimezone(timezone.utc).date().isoformat()
            if day_str in trend_map and str(risk_val) in trend_map[day_str]:
                trend_map[day_str][str(risk_val)] += 1

        recent_rows = conn.execute(
            select(
                ScanLog.timestamp,
                ScanLog.scan_type,
                ScanLog.scam_category,
                ScanLog.risk_level,
            )
            .order_by(ScanLog.id.desc())
            .limit(10)
        ).all()
        recent_metadata: List[Dict[str, str]] = [
            {
                "timestamp": _format_iso_utc(r[0]) if isinstance(r[0], datetime) else str(r[0]),
                "scanType": str(r[1]),
                "scamCategory": str(r[2]),
                "riskLevel": str(r[3]),
            }
            for r in recent_rows
        ]

        inspector = inspect(conn)
        sos_alerts_count = (
            int(conn.execute(select(func.count()).select_from(SosAlert)).scalar_one())
            if inspector.has_table("sos_alerts")
            else 0
        )

    top_category = cat_labels[0] if cat_labels else "None logged"
    top_scan_type = (
        max(ordered_types, key=lambda t: type_map.get(t, 0)) if total_scans > 0 else "text"
    )

    return {
        "summary": {
            "totalScans": total_scans,
            "highRiskCount": high_cnt,
            "cautionCount": caution_cnt,
            "safeCount": safe_cnt,
            "sosAlertsCount": sos_alerts_count,
            "topCategory": top_category,
            "topScanType": top_scan_type,
        },
        "riskDistributionChart": {
            "labels": ["High Risk", "Caution", "Safe"],
            "datasets": [
                {
                    "label": "Scans by Risk Level",
                    "data": [high_cnt, caution_cnt, safe_cnt],
                    "backgroundColor": ["#ef4444", "#f59e0b", "#10b981"],
                    "borderColor": ["#dc2626", "#d97706", "#059669"],
                    "borderWidth": 1,
                }
            ],
        },
        "scanTypeChart": {
            "labels": ordered_types,
            "datasets": [
                {
                    "label": "Scans by Type",
                    "data": type_counts,
                    "backgroundColor": [
                        "#35f2a0",
                        "#5df0d0",
                        "#fbbf24",
                        "#60a5fa",
                        "#a78bfa",
                        "#f87171",
                    ],
                    "borderWidth": 1,
                }
            ],
        },
        "topCategoriesChart": {
            "labels": cat_labels,
            "datasets": [
                {
                    "label": "Scam Categories",
                    "data": cat_counts,
                    "backgroundColor": "#35f2a0",
                    "borderColor": "#10b981",
                    "borderWidth": 1,
                }
            ],
        },
        "dailyTrendChart": {
            "labels": day_keys,
            "datasets": [
                {
                    "label": "High Risk",
                    "data": [trend_map[d]["HIGH_RISK"] for d in day_keys],
                    "borderColor": "#ef4444",
                    "backgroundColor": "rgba(239, 68, 68, 0.2)",
                },
                {
                    "label": "Caution",
                    "data": [trend_map[d]["CAUTION"] for d in day_keys],
                    "borderColor": "#f59e0b",
                    "backgroundColor": "rgba(245, 158, 11, 0.2)",
                },
                {
                    "label": "Safe",
                    "data": [trend_map[d]["SAFE"] for d in day_keys],
                    "borderColor": "#10b981",
                    "backgroundColor": "rgba(16, 185, 129, 0.2)",
                },
            ],
        },
        "recentMetadata": recent_metadata,
    }


def get_reported_number_count(
    phone_key: str,
    db_path: Optional[Path] = None,
) -> int:
    """
    Return how many times a caller number has been flagged high risk, querying the
    hashed phone key (plus legacy unhashed SQLite rows if present).
    """
    clean_key = (phone_key or "").strip()
    if not clean_key:
        return 0
    hashed_key = hash_phone_key(clean_key)
    lookup_keys = [hashed_key] if hashed_key == clean_key else [hashed_key, clean_key]

    engine = get_engine(db_path=db_path)
    with engine.connect() as conn:
        rows = conn.execute(
            select(ReportedNumber.report_count).where(
                ReportedNumber.phone_key.in_(lookup_keys)
            )
        ).all()
    return sum(int(r[0]) for r in rows)


def increment_reported_number(
    phone_key: str,
    display_number: str = "",
    scam_type: str = "Spam / Fraud Call",
    country_code: str = "",
    region: str = "",
    db_path: Optional[Path] = None,
) -> int:
    """
    Atomically increment the community report counter for a high-risk caller number,
    storing ONLY a salted/domain-separated SHA-256 hash (`phone_key`) and masked label.
    """
    clean_key = (phone_key or "").strip()
    if not clean_key:
        return 0

    hashed_key = hash_phone_key(clean_key)
    masked_display = mask_display_number(display_number or clean_key)
    clean_scam = (scam_type or "Spam / Fraud Call").strip()[:100]
    clean_cc = (country_code or "").strip()[:12]
    clean_region = (region or "").strip()[:80]
    now = datetime.now(timezone.utc)

    engine = get_engine(db_path=db_path)
    insert_fn = pg_insert if engine.dialect.name == "postgresql" else sqlite_insert

    with engine.begin() as conn:
        # Fold any legacy plaintext SQLite row into the hashed key cleanly
        legacy_count = 0
        if hashed_key != clean_key:
            legacy_row = conn.execute(
                select(ReportedNumber.report_count).where(ReportedNumber.phone_key == clean_key)
            ).fetchone()
            if legacy_row:
                legacy_count = int(legacy_row[0])
                conn.execute(
                    ReportedNumber.__table__.delete().where(ReportedNumber.phone_key == clean_key)
                )

        increment_amount = 1 + legacy_count
        stmt = insert_fn(ReportedNumber).values(
            phone_key=hashed_key,
            display_number=masked_display,
            report_count=increment_amount,
            last_scam_type=clean_scam,
            country_code=clean_cc,
            region=clean_region,
            last_reported_at=now,
        )
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=[ReportedNumber.phone_key],
            set_={
                "report_count": ReportedNumber.report_count + increment_amount,
                "display_number": masked_display,
                "last_scam_type": clean_scam,
                "country_code": text(
                    "CASE WHEN excluded.country_code != '' THEN excluded.country_code "
                    "ELSE reported_numbers.country_code END"
                ),
                "region": text(
                    "CASE WHEN excluded.region != '' THEN excluded.region "
                    "ELSE reported_numbers.region END"
                ),
                "last_reported_at": now,
            },
        )
        conn.execute(upsert_stmt)

        new_count = conn.execute(
            select(ReportedNumber.report_count).where(ReportedNumber.phone_key == hashed_key)
        ).scalar_one()
        return int(new_count)


def prune_old_scan_logs(
    retention_days: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> int:
    """Delete anonymized scan_logs older than retention_days (default SCAN_LOG_RETENTION_DAYS or 365)."""
    days = (
        retention_days
        if retention_days is not None
        else max(1, int(os.getenv("SCAN_LOG_RETENTION_DAYS", "365")))
    )
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    engine = get_engine(db_path=db_path)
    with engine.begin() as conn:
        result = conn.execute(
            ScanLog.__table__.delete().where(ScanLog.timestamp < cutoff)
        )
        return int(result.rowcount or 0)


def consume_rate_limit(
    bucket_key: str,
    limit: int,
    window_seconds: int,
    now: Optional[datetime] = None,
    db_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Atomically increment a shared cross-worker rate-limit bucket in PostgreSQL or SQLite.
    If the current window has expired (`window_start <= now - window_seconds`), resets to 1.
    """
    current_time = now.astimezone(timezone.utc) if now else datetime.now(timezone.utc)
    # Truncate microseconds so SQLite ISO second comparisons remain monotonic
    current_time = current_time.replace(microsecond=0)
    window_cutoff = current_time - timedelta(seconds=max(1, window_seconds))

    engine = get_engine(db_path=db_path)
    insert_fn = pg_insert if engine.dialect.name == "postgresql" else sqlite_insert

    with engine.begin() as conn:
        stmt = insert_fn(RateLimitBucket).values(
            bucket_key=bucket_key[:96],
            window_start=current_time,
            request_count=1,
        )
        expired_cond = RateLimitBucket.window_start <= window_cutoff
        upsert_stmt = stmt.on_conflict_do_update(
            index_elements=[RateLimitBucket.bucket_key],
            set_={
                "request_count": case(
                    (expired_cond, 1),
                    else_=RateLimitBucket.request_count + 1,
                ),
                "window_start": case(
                    (expired_cond, current_time),
                    else_=RateLimitBucket.window_start,
                ),
            },
        )
        conn.execute(upsert_stmt)

        row = conn.execute(
            select(RateLimitBucket.request_count, RateLimitBucket.window_start).where(
                RateLimitBucket.bucket_key == bucket_key[:96]
            )
        ).fetchone()

    count = int(row[0]) if row else 1
    win_start = (
        row[1]
        if row and isinstance(row[1], datetime)
        else _parse_utc_timestamp(str(row[1])) if row
        else current_time
    )
    elapsed = max(0, int((current_time - win_start.astimezone(timezone.utc)).total_seconds()))
    retry_after = max(1, window_seconds - elapsed)
    allowed = count <= max(1, limit)
    remaining = max(0, limit - count)
    return {
        "allowed": allowed,
        "count": count,
        "limit": limit,
        "remaining": remaining,
        "retryAfter": retry_after,
    }
