import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List, Literal


DB_PATH = Path(__file__).resolve().parent / "scam_stats.db"
ScanType = Literal["text", "url", "image", "audio", "call", "apk"]
RiskLevel = Literal["SAFE", "CAUTION", "HIGH_RISK"]

_DB_LOCK = Lock()


def _get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    """Create the anonymized scan_logs table and seed baseline telemetry if empty."""
    with _DB_LOCK:
        conn = _get_connection(db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS scan_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    scan_type TEXT NOT NULL CHECK(scan_type IN ('text', 'url', 'image', 'audio', 'call', 'apk')),
                    scam_category TEXT NOT NULL,
                    risk_level TEXT NOT NULL CHECK(risk_level IN ('SAFE', 'CAUTION', 'HIGH_RISK'))
                )
                """
            )
            tbl_row = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name='scan_logs'"
            ).fetchone()
            if tbl_row and tbl_row["sql"] and "'call'" not in tbl_row["sql"]:
                conn.execute("ALTER TABLE scan_logs RENAME TO scan_logs_legacy")
                conn.execute(
                    """
                    CREATE TABLE scan_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        scan_type TEXT NOT NULL CHECK(scan_type IN ('text', 'url', 'image', 'audio', 'call', 'apk')),
                        scam_category TEXT NOT NULL,
                        risk_level TEXT NOT NULL CHECK(risk_level IN ('SAFE', 'CAUTION', 'HIGH_RISK'))
                    )
                    """
                )
                conn.execute(
                    "INSERT INTO scan_logs (id, timestamp, scan_type, scam_category, risk_level) "
                    "SELECT id, timestamp, scan_type, scam_category, risk_level FROM scan_logs_legacy"
                )
                conn.execute("DROP TABLE scan_logs_legacy")
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scan_logs_ts ON scan_logs(timestamp)"
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sos_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    scam_type TEXT NOT NULL,
                    delivery_status TEXT NOT NULL,
                    language TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reported_numbers (
                    phone_key TEXT PRIMARY KEY,
                    display_number TEXT NOT NULL,
                    report_count INTEGER NOT NULL DEFAULT 0,
                    last_scam_type TEXT NOT NULL DEFAULT 'Spam / Fraud Call',
                    country_code TEXT NOT NULL DEFAULT '',
                    region TEXT NOT NULL DEFAULT '',
                    last_reported_at TEXT NOT NULL
                )
                """
            )
            count_row = conn.execute("SELECT COUNT(*) AS cnt FROM scan_logs").fetchone()
            if count_row and count_row["cnt"] == 0:
                now = datetime.now(timezone.utc)
                seed_rows = [
                    ((now - timedelta(days=5, hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"), "text", "Digital Arrest (Fake CBI / Police)", "HIGH_RISK"),
                    ((now - timedelta(days=5, hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "url", "Fake BESCOM / Utility Bill", "HIGH_RISK"),
                    ((now - timedelta(days=4, hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ"), "text", "Normal / Non-Malicious Message", "SAFE"),
                    ((now - timedelta(days=4, hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), "apk", "Malicious Banking / RTO Trojan APK", "HIGH_RISK"),
                    ((now - timedelta(days=3, hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"), "audio", "Courier / Customs Impersonation Call", "HIGH_RISK"),
                    ((now - timedelta(days=3, hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), "url", "Suspicious Promotional Link", "CAUTION"),
                    ((now - timedelta(days=2, hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"), "image", "Fake Police / Digital Arrest Screenshot", "HIGH_RISK"),
                    ((now - timedelta(days=2, hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "text", "Normal / Non-Malicious Message", "SAFE"),
                    ((now - timedelta(days=1, hours=7)).strftime("%Y-%m-%dT%H:%M:%SZ"), "url", "Fake BESCOM / Utility Bill", "HIGH_RISK"),
                    ((now - timedelta(days=1, hours=4)).strftime("%Y-%m-%dT%H:%M:%SZ"), "apk", "Verify Official Publisher on Google Play", "CAUTION"),
                    ((now - timedelta(days=1, hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), "audio", "Normal Voice Recording", "SAFE"),
                    ((now - timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"), "image", "Digital Arrest (Fake CBI / Police)", "HIGH_RISK"),
                    ((now - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ"), "text", "UPI Collect Fraud", "CAUTION"),
                    ((now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "text", "Normal / Non-Malicious Message", "SAFE"),
                ]
                conn.executemany(
                    "INSERT INTO scan_logs (timestamp, scan_type, scam_category, risk_level) VALUES (?, ?, ?, ?)",
                    seed_rows,
                )
            conn.commit()
        finally:
            conn.close()


def infer_text_or_url_type(raw_text: str) -> ScanType:
    """Classify a text submission as 'url' if it contains web links, otherwise 'text'."""
    lower = (raw_text or "").lower()
    if "http://" in lower or "https://" in lower or "www." in lower:
        return "url"
    return "text"


def log_scan_metadata(
    scan_type: ScanType,
    scam_category: str,
    risk_level: RiskLevel,
    db_path: Path = DB_PATH,
) -> None:
    """
    Persist ONLY anonymized scan metadata (timestamp, scan_type, scam_category, risk_level).
    Never stores raw messages, filenames, transcripts, OCR text, or personal user info.
    """
    normalized_type: ScanType = scan_type if scan_type in ("text", "url", "image", "audio", "call", "apk") else "text"
    normalized_risk: RiskLevel = risk_level if risk_level in ("SAFE", "CAUTION", "HIGH_RISK") else "CAUTION"
    clean_category = (scam_category or "AI Threat Analysis").strip()[:120]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with _DB_LOCK:
        conn = _get_connection(db_path)
        try:
            conn.execute(
                "INSERT INTO scan_logs (timestamp, scan_type, scam_category, risk_level) VALUES (?, ?, ?, ?)",
                (ts, normalized_type, clean_category, normalized_risk),
            )
            conn.commit()
        finally:
            conn.close()


def log_sos_alert(
    scam_type: str,
    delivery_status: str = "fallback",
    language: str = "en",
    db_path: Path = DB_PATH,
) -> None:
    """
    Persist an anonymized SOS alert trigger in scam_stats.db (never stores phone numbers or names)
    and record a HIGH_RISK Digital Arrest SOS event in scan_logs so dashboard stats reflect SOS activity.
    """
    clean_scam = (scam_type or "Suspected Cyber Scam").strip()[:80]
    clean_status = "sent" if delivery_status == "sent" else "fallback"
    clean_lang = (language or "en").strip().lower()[:10]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with _DB_LOCK:
        conn = _get_connection(db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sos_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    scam_type TEXT NOT NULL,
                    delivery_status TEXT NOT NULL,
                    language TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS reported_numbers (
                    phone_key TEXT PRIMARY KEY,
                    display_number TEXT NOT NULL,
                    report_count INTEGER NOT NULL DEFAULT 0,
                    last_scam_type TEXT NOT NULL DEFAULT 'Spam / Fraud Call',
                    country_code TEXT NOT NULL DEFAULT '',
                    region TEXT NOT NULL DEFAULT '',
                    last_reported_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "INSERT INTO sos_alerts (timestamp, scam_type, delivery_status, language) VALUES (?, ?, ?, ?)",
                (ts, clean_scam, clean_status, clean_lang),
            )
            conn.commit()
        finally:
            conn.close()

    sos_category = f"SOS Alert: {clean_scam}"[:120]
    log_scan_metadata("text", sos_category, "HIGH_RISK", db_path=db_path)


def get_chartjs_stats(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Query scam_stats.db and format anonymized aggregates cleanly for Chart.js."""
    with _DB_LOCK:
        conn = _get_connection(db_path)
        try:
            total_scans = conn.execute("SELECT COUNT(*) FROM scan_logs").fetchone()[0]

            risk_rows = conn.execute(
                "SELECT risk_level, COUNT(*) AS cnt FROM scan_logs GROUP BY risk_level"
            ).fetchall()
            risk_map = {row["risk_level"]: int(row["cnt"]) for row in risk_rows}
            high_cnt = risk_map.get("HIGH_RISK", 0)
            caution_cnt = risk_map.get("CAUTION", 0)
            safe_cnt = risk_map.get("SAFE", 0)

            type_rows = conn.execute(
                "SELECT scan_type, COUNT(*) AS cnt FROM scan_logs GROUP BY scan_type"
            ).fetchall()
            type_map = {row["scan_type"]: int(row["cnt"]) for row in type_rows}
            ordered_types = ["text", "url", "image", "audio", "call", "apk"]
            type_counts = [type_map.get(t, 0) for t in ordered_types]

            cat_rows = conn.execute(
                """
                SELECT scam_category, COUNT(*) AS cnt
                FROM scan_logs
                GROUP BY scam_category
                ORDER BY cnt DESC, scam_category ASC
                LIMIT 6
                """
            ).fetchall()
            cat_labels = [row["scam_category"] for row in cat_rows]
            cat_counts = [int(row["cnt"]) for row in cat_rows]

            # Build last 7 UTC days trend for Chart.js stacked/multi-line chart
            today_utc = datetime.now(timezone.utc).date()
            day_keys = [(today_utc - timedelta(days=offset)).isoformat() for offset in range(6, -1, -1)]
            trend_map: Dict[str, Dict[str, int]] = {
                day: {"HIGH_RISK": 0, "CAUTION": 0, "SAFE": 0} for day in day_keys
            }
            trend_rows = conn.execute(
                """
                SELECT substr(timestamp, 1, 10) AS day, risk_level, COUNT(*) AS cnt
                FROM scan_logs
                WHERE substr(timestamp, 1, 10) >= ?
                GROUP BY day, risk_level
                """,
                (day_keys[0],),
            ).fetchall()
            for row in trend_rows:
                day = row["day"]
                rl = row["risk_level"]
                if day in trend_map and rl in trend_map[day]:
                    trend_map[day][rl] = int(row["cnt"])

            recent_rows = conn.execute(
                """
                SELECT timestamp, scan_type, scam_category, risk_level
                FROM scan_logs
                ORDER BY id DESC
                LIMIT 10
                """
            ).fetchall()
            recent_metadata: List[Dict[str, str]] = [
                {
                    "timestamp": row["timestamp"],
                    "scanType": row["scan_type"],
                    "scamCategory": row["scam_category"],
                    "riskLevel": row["risk_level"],
                }
                for row in recent_rows
            ]

            sos_table = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='sos_alerts'"
            ).fetchone()
            sos_alerts_count = (
                int(conn.execute("SELECT COUNT(*) FROM sos_alerts").fetchone()[0])
                if sos_table
                else 0
            )
        finally:
            conn.close()

    top_category = cat_labels[0] if cat_labels else "None"
    top_scan_type = max(ordered_types, key=lambda t: type_map.get(t, 0)) if total_scans > 0 else "text"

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


def _ensure_reported_numbers_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS reported_numbers (
            phone_key TEXT PRIMARY KEY,
            display_number TEXT NOT NULL,
            report_count INTEGER NOT NULL DEFAULT 0,
            last_scam_type TEXT NOT NULL DEFAULT 'Spam / Fraud Call',
            country_code TEXT NOT NULL DEFAULT '',
            region TEXT NOT NULL DEFAULT '',
            last_reported_at TEXT NOT NULL
        )
        """
    )


def get_reported_number_count(
    phone_key: str,
    db_path: Path = DB_PATH,
) -> int:
    """Return how many times an exact normalized phone number has been flagged high risk."""
    clean_key = (phone_key or "").strip()
    if not clean_key:
        return 0
    with _DB_LOCK:
        conn = _get_connection(db_path)
        try:
            _ensure_reported_numbers_table(conn)
            row = conn.execute(
                "SELECT report_count FROM reported_numbers WHERE phone_key = ?",
                (clean_key,),
            ).fetchone()
            return int(row["report_count"]) if row else 0
        finally:
            conn.close()


def increment_reported_number(
    phone_key: str,
    display_number: str = "",
    scam_type: str = "Spam / Fraud Call",
    country_code: str = "",
    region: str = "",
    db_path: Path = DB_PATH,
) -> int:
    """Atomically increment the community report counter for a high-risk phone number."""
    clean_key = (phone_key or "").strip()
    if not clean_key:
        return 0
    clean_display = (display_number or clean_key).strip()[:40]
    clean_scam = (scam_type or "Spam / Fraud Call").strip()[:100]
    clean_cc = (country_code or "").strip()[:12]
    clean_region = (region or "").strip()[:80]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    with _DB_LOCK:
        conn = _get_connection(db_path)
        try:
            _ensure_reported_numbers_table(conn)
            conn.execute(
                """
                INSERT INTO reported_numbers (
                    phone_key, display_number, report_count, last_scam_type, country_code, region, last_reported_at
                ) VALUES (?, ?, 1, ?, ?, ?, ?)
                ON CONFLICT(phone_key) DO UPDATE SET
                    report_count = reported_numbers.report_count + 1,
                    display_number = excluded.display_number,
                    last_scam_type = excluded.last_scam_type,
                    country_code = CASE WHEN excluded.country_code != '' THEN excluded.country_code ELSE reported_numbers.country_code END,
                    region = CASE WHEN excluded.region != '' THEN excluded.region ELSE reported_numbers.region END,
                    last_reported_at = excluded.last_reported_at
                """,
                (clean_key, clean_display, clean_scam, clean_cc, clean_region, ts),
            )
            conn.commit()
            row = conn.execute(
                "SELECT report_count FROM reported_numbers WHERE phone_key = ?",
                (clean_key,),
            ).fetchone()
            return int(row["report_count"]) if row else 1
        finally:
            conn.close()
