from collections import deque
from threading import Lock
from typing import Dict, List

from database import get_chartjs_stats
from schemas import (
    AnalyzeResponse,
    DashboardCategory,
    DashboardKPIs,
    DashboardResponse,
    DashboardRiskSlice,
    DashboardTickerItem,
)

_CATEGORY_BAR_COLORS: List[str] = [
    "bg-red-500",
    "bg-amber-500",
    "bg-orange-500",
    "bg-rose-600",
]


def _format_indian_number(value: int) -> str:
    """Format an integer using Indian numbering commas (e.g. 1,48,920)."""
    s = str(max(0, value))
    if len(s) <= 3:
        return s
    last_three = s[-3:]
    rest = s[:-3]
    parts = []
    while len(rest) > 2:
        parts.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.append(rest)
    parts.reverse()
    return f"{','.join(parts)},{last_three}"


class TelemetryStore:
    """
    Thread-safe telemetry bridge backed by real SQLite database aggregates
    (scam_stats.db) without fabricated baseline offsets.
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._next_alert_num = 1
        # Optional in-process summaries of live session high/caution detections
        self._session_ticker: deque = deque(maxlen=10)

    def record_scan(self, result: AnalyzeResponse) -> None:
        if result.riskLevel not in ("HIGH_RISK", "CAUTION"):
            return
        summary = (result.explanation or "").strip()
        if len(summary) > 120:
            summary = summary[:117].rstrip() + "..."
        with self._lock:
            alert_id = f"LIVE-{self._next_alert_num}"
            self._next_alert_num += 1
            self._session_ticker.appendleft(
                {
                    "id": alert_id,
                    "city": "Live Session Scan",
                    "type": result.category[:40],
                    "risk": result.riskLevel,
                    "time": "Just now",
                    "summary": summary or f"Detected {result.category}.",
                }
            )

    def record_sos(self, scam_type: str, language: str = "en") -> None:
        clean_scam = (scam_type or "Digital Arrest SOS").strip()[:40]
        lang_upper = (language or "en").strip().upper()
        with self._lock:
            alert_id = f"SOS-{self._next_alert_num}"
            self._next_alert_num += 1
            self._session_ticker.appendleft(
                {
                    "id": alert_id,
                    "city": f"Citizen SOS ({lang_upper})",
                    "type": clean_scam,
                    "risk": "HIGH_RISK",
                    "time": "Just now",
                    "summary": f"Emergency WhatsApp SOS alert triggered for {clean_scam}.",
                }
            )

    def snapshot(self) -> DashboardResponse:
        sqlite_stats = get_chartjs_stats()
        sqlite_summary = sqlite_stats.get("summary", {})
        db_total = int(sqlite_summary.get("totalScans", 0))
        db_high = int(sqlite_summary.get("highRiskCount", 0))
        db_caution = int(sqlite_summary.get("cautionCount", 0))
        db_safe = int(sqlite_summary.get("safeCount", 0))
        sos_alerts_count = int(sqlite_summary.get("sosAlertsCount", 0))

        if db_total > 0:
            high_pct = round((db_high / db_total) * 100)
            caution_pct = round((db_caution / db_total) * 100)
            safe_pct = max(0, 100 - high_pct - caution_pct)
        else:
            high_pct = 0
            caution_pct = 0
            safe_pct = 0

        top_cat_chart = sqlite_stats.get("topCategoriesChart", {})
        raw_cat_labels = list(top_cat_chart.get("labels") or [])
        raw_cat_counts = list(
            ((top_cat_chart.get("datasets") or [{}])[0]).get("data") or []
        )
        max_cat_count = max((int(c) for c in raw_cat_counts[:4]), default=0)

        categories: List[DashboardCategory] = []
        for idx, (label, raw_cnt) in enumerate(zip(raw_cat_labels[:4], raw_cat_counts[:4])):
            cnt = int(raw_cnt)
            pct = (
                min(100, max(4, round((cnt / max_cat_count) * 100)))
                if max_cat_count > 0 and cnt > 0
                else 0
            )
            categories.append(
                DashboardCategory(
                    name=str(label),
                    count=cnt,
                    percent=pct,
                    color=_CATEGORY_BAR_COLORS[idx % len(_CATEGORY_BAR_COLORS)],
                )
            )

        risk_breakdown = [
            DashboardRiskSlice(
                label="High Risk",
                value=high_pct,
                count=db_high,
                stroke="#ef4444",
                badgeClass="bg-red-100 text-red-700 border-red-200",
            ),
            DashboardRiskSlice(
                label="Suspicious",
                value=caution_pct,
                count=db_caution,
                stroke="#f59e0b",
                badgeClass="bg-amber-100 text-amber-800 border-amber-200",
            ),
            DashboardRiskSlice(
                label="Safe",
                value=safe_pct,
                count=db_safe,
                stroke="#10b981",
                badgeClass="bg-emerald-100 text-emerald-800 border-emerald-200",
            ),
        ]

        kpis = DashboardKPIs(
            totalScans=_format_indian_number(db_total),
            scamsBlocked=_format_indian_number(db_high),
            topScamType=sqlite_summary.get("topCategory") or "None logged",
            topLanguage="EN / KN / HI / TE",
            weeklyGrowth=f"{db_caution} caution • {db_safe} safe (SQLite)",
            savedEstimate=f"{sos_alerts_count} SOS alerts logged",
        )

        # Build liveTicker purely from real SQLite scan_logs + current-session events
        recent_rows = list(sqlite_stats.get("recentMetadata") or [])
        with self._lock:
            session_items = [DashboardTickerItem(**item) for item in self._session_ticker]

        db_ticker_items: List[DashboardTickerItem] = []
        for idx, row in enumerate(recent_rows):
            scan_type = str(row.get("scanType") or "text").upper()
            risk_lvl = str(row.get("riskLevel") or "CAUTION")
            category = str(row.get("scamCategory") or "AI Threat Analysis")
            ts = str(row.get("timestamp") or "")
            db_ticker_items.append(
                DashboardTickerItem(
                    id=f"DB-{idx + 1}",
                    city=f"SQLite Channel: {scan_type}",
                    type=category[:40],
                    risk=risk_lvl if risk_lvl in ("HIGH_RISK", "CAUTION", "SAFE") else "CAUTION",
                    time=ts,
                    summary=f"Anonymized {scan_type.lower()} scan logged with risk classification {risk_lvl}.",
                )
            )

        combined_ticker = (session_items + db_ticker_items)[:10]

        return DashboardResponse(
            kpis=kpis,
            categories=categories,
            riskBreakdown=risk_breakdown,
            liveTicker=combined_ticker,
            isDemoData=False,
            dataSource="database",
        )


telemetry_store = TelemetryStore()
