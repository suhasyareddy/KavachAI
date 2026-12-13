from collections import deque
from threading import Lock
from typing import Dict

from database import get_chartjs_stats
from schemas import (
    AnalyzeResponse,
    DashboardCategory,
    DashboardKPIs,
    DashboardResponse,
    DashboardRiskSlice,
    DashboardTickerItem,
)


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
    """Thread-safe in-memory store for dashboard KPIs, breakdown, and live ticker."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._total_scans = 148920
        self._risk_counts: Dict[str, int] = {
            "HIGH_RISK": 52340,
            "CAUTION": 35740,
            "SAFE": 60840,
        }
        self._categories = [
            {
                "name": "Digital Arrest (Fake CBI / Police)",
                "count": 18420,
                "color": "bg-red-500",
                "keywords": ["arrest", "cbi", "police", "trai", "warrant", "cyber cell"],
            },
            {
                "name": "Fake BESCOM / Electricity Bill",
                "count": 14190,
                "color": "bg-amber-500",
                "keywords": ["bescom", "electricity", "power", "meter", "utility", "bill"],
            },
            {
                "name": "Fake Courier / Customs Parcel",
                "count": 11250,
                "color": "bg-orange-500",
                "keywords": ["courier", "fedex", "customs", "parcel", "seized", "ivr"],
            },
            {
                "name": "Malicious APK (RTO / Wedding / KYC)",
                "count": 8480,
                "color": "bg-rose-600",
                "keywords": ["apk", "challan", "rto", "wedding", "trojan", "kyc"],
            },
        ]
        self._next_alert_num = 9042
        self._ticker: deque = deque(
            [
                {
                    "id": "ALT-9041",
                    "city": "Indiranagar, Bengaluru",
                    "type": "Digital Arrest",
                    "risk": "HIGH_RISK",
                    "time": "2 mins ago",
                    "summary": "Fake 'TRAI + Mumbai Cyber Cell' video call demanding ₹1.5L verification deposit.",
                },
                {
                    "id": "ALT-9040",
                    "city": "Whitefield, Bengaluru",
                    "type": "Fake BESCOM SMS",
                    "risk": "HIGH_RISK",
                    "time": "6 mins ago",
                    "summary": "SMS claiming meter disconnection at 9:30 PM with .top phishing payment URL.",
                },
                {
                    "id": "ALT-9039",
                    "city": "Koramangala, Bengaluru",
                    "type": "Malicious APK",
                    "risk": "HIGH_RISK",
                    "time": "11 mins ago",
                    "summary": "WhatsApp file 'Wedding_Card_Invite.apk' flagged for SMS OTP-stealing permissions.",
                },
                {
                    "id": "ALT-9038",
                    "city": "Jayanagar, Bengaluru",
                    "type": "UPI Collect Fraud",
                    "risk": "CAUTION",
                    "time": "17 mins ago",
                    "summary": "OLX buyer sent ₹15,000 'Receive Money' UPI request instead of sending payment.",
                },
                {
                    "id": "ALT-9037",
                    "city": "HSR Layout, Bengaluru",
                    "type": "Fake Courier Call",
                    "risk": "HIGH_RISK",
                    "time": "24 mins ago",
                    "summary": "IVR claiming FedEx parcel to Thailand seized; asked caller to press 9 for officer.",
                },
            ],
            maxlen=12,
        )

    def record_scan(self, result: AnalyzeResponse) -> None:
        with self._lock:
            self._total_scans += 1
            self._risk_counts[result.riskLevel] = (
                self._risk_counts.get(result.riskLevel, 0) + 1
            )

            category_lower = result.category.lower()
            if result.riskLevel in ("HIGH_RISK", "CAUTION"):
                matched = False
                for item in self._categories:
                    if any(kw in category_lower for kw in item["keywords"]):
                        item["count"] += 1
                        matched = True
                        break
                if not matched:
                    self._categories[0]["count"] += 1

                alert_id = f"ALT-{self._next_alert_num}"
                self._next_alert_num += 1
                summary = result.explanation.strip()
                if len(summary) > 120:
                    summary = summary[:117].rstrip() + "..."
                self._ticker.appendleft(
                    {
                        "id": alert_id,
                        "city": "Bengaluru Live Scan",
                        "type": result.category[:40],
                        "risk": result.riskLevel,
                        "time": "Just now",
                        "summary": summary,
                    }
                )

    def record_sos(self, scam_type: str, language: str = "en") -> None:
        clean_scam = (scam_type or "Digital Arrest SOS").strip()[:40]
        lang_upper = (language or "en").strip().upper()
        with self._lock:
            self._total_scans += 1
            self._risk_counts["HIGH_RISK"] = self._risk_counts.get("HIGH_RISK", 0) + 1
            self._categories[0]["count"] += 1
            alert_id = f"SOS-{self._next_alert_num}"
            self._next_alert_num += 1
            self._ticker.appendleft(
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

        with self._lock:
            high_count = 52340 + db_high
            caution_count = 35740 + db_caution
            safe_count = 60840 + db_safe
            total_all = max(1, 148920 + db_total)

            high_pct = round((high_count / total_all) * 100)
            caution_pct = round((caution_count / total_all) * 100)
            safe_pct = max(0, 100 - high_pct - caution_pct)

            max_cat_count = max((c["count"] for c in self._categories), default=1)
            categories = [
                DashboardCategory(
                    name=c["name"],
                    count=c["count"],
                    percent=min(100, max(10, round((c["count"] / max_cat_count) * 88))),
                    color=c["color"],
                )
                for c in self._categories
            ]

            risk_breakdown = [
                DashboardRiskSlice(
                    label="High Risk",
                    value=high_pct,
                    count=high_count,
                    stroke="#ef4444",
                    badgeClass="bg-red-100 text-red-700 border-red-200",
                ),
                DashboardRiskSlice(
                    label="Suspicious",
                    value=caution_pct,
                    count=caution_count,
                    stroke="#f59e0b",
                    badgeClass="bg-amber-100 text-amber-800 border-amber-200",
                ),
                DashboardRiskSlice(
                    label="Safe",
                    value=safe_pct,
                    count=safe_count,
                    stroke="#10b981",
                    badgeClass="bg-emerald-100 text-emerald-800 border-emerald-200",
                ),
            ]

            kpis = DashboardKPIs(
                totalScans=_format_indian_number(148920 + db_total),
                scamsBlocked=_format_indian_number(high_count),
                topScamType=sqlite_summary.get("topCategory") or "Digital Arrest",
                topLanguage="English / Kannada",
                weeklyGrowth="+18.4% vs last week",
                savedEstimate="₹4.2 Cr+ protected",
            )

            ticker = [DashboardTickerItem(**item) for item in self._ticker]

            return DashboardResponse(
                kpis=kpis,
                categories=categories,
                riskBreakdown=risk_breakdown,
                liveTicker=ticker,
            )


telemetry_store = TelemetryStore()
