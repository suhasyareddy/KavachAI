"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  ShieldCheck,
  Flame,
  Languages,
  RefreshCw,
  MapPin,
  Clock,
  Radio,
} from "lucide-react";
import AppLoader from "@/components/AppLoader";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import TranslateTextButton from "@/components/TranslateTextButton";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { fetchDashboardStats } from "@/lib/api";
import { MOCK_DASHBOARD_DATA } from "@/data/mockData";

export default function LiveDashboardPage() {
  const { t } = useLanguage();
  const { mode } = useAppMode();

  const [data, setData] = useState({ ...MOCK_DASHBOARD_DATA, source: "demo" });
  const [loading, setLoading] = useState(false);
  const [riskFilter, setRiskFilter] = useState("ALL");

  const activeLoadsRef = useRef(0);
  const loadSeqRef = useRef(0);

  const loadDashboard = useCallback(async () => {
    const seq = ++loadSeqRef.current;
    activeLoadsRef.current += 1;
    setLoading(true);
    try {
      const result = await fetchDashboardStats(mode);
      if (seq === loadSeqRef.current) {
        setData(result);
      }
    } finally {
      activeLoadsRef.current = Math.max(0, activeLoadsRef.current - 1);
      if (activeLoadsRef.current === 0) {
        setLoading(false);
      }
    }
  }, [mode]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const kpiCards = [
    {
      label: t.dashboard.kpiTotalScans,
      value: data.kpis.totalScans,
      sub: data.kpis.weeklyGrowth,
      Icon: Activity,
      variant: "indigo",
      iconCls:
        "bg-teal-100 text-teal-800 border border-teal-300 dark:bg-teal-500/20 dark:text-[#5df0d0] dark:border-teal-400/45",
    },
    {
      label: t.dashboard.kpiScamsBlocked,
      value: data.kpis.scamsBlocked,
      sub: data.kpis.savedEstimate,
      Icon: ShieldCheck,
      variant: "success",
      iconCls:
        "bg-emerald-100 text-emerald-800 border border-emerald-300 dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-emerald-400/50",
    },
    {
      label: t.dashboard.kpiTopType,
      value: data.kpis.topScamType,
      sub: data.source === "live" ? "From SQLite scan_logs" : "Sample demo category",
      Icon: Flame,
      variant: "danger",
      iconCls:
        "bg-red-100 text-red-800 border border-red-300 dark:bg-red-500/20 dark:text-red-300 dark:border-red-400/50",
    },
    {
      label: t.dashboard.kpiTopLang,
      value: data.kpis.topLanguage,
      sub: "EN / KN / HI / TE",
      Icon: Languages,
      variant: "warning",
      iconCls:
        "bg-amber-100 text-amber-800 border border-amber-300 dark:bg-amber-500/20 dark:text-amber-300 dark:border-amber-400/50",
    },
  ];

  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  let cumulativePercent = 0;

  const filteredTicker = data.liveTicker.filter((item) => {
    if (riskFilter === "ALL") return true;
    return item.risk === riskFilter;
  });

  const totalRiskCount = data.riskBreakdown.reduce(
    (sum, item) => sum + (typeof item.count === "number" ? item.count : item.value || 0),
    0
  );

  const activeTrend =
    data.source === "live"
      ? data.sqliteStats?.dailyTrendChart || null
      : data.dailyTrendChart || MOCK_DASHBOARD_DATA.dailyTrendChart;
  const trendLabels = Array.isArray(activeTrend?.labels) ? activeTrend.labels : [];
  const trendHighData = activeTrend?.datasets?.[0]?.data || [];
  const trendCautionData = activeTrend?.datasets?.[1]?.data || [];
  const trendSafeData = activeTrend?.datasets?.[2]?.data || [];
  const dailyTotals = trendLabels.map(
    (_, idx) =>
      Number(trendHighData[idx] || 0) +
      Number(trendCautionData[idx] || 0) +
      Number(trendSafeData[idx] || 0)
  );
  const totalTrendScans = dailyTotals.reduce((a, b) => a + b, 0);
  const maxDailyTotal = Math.max(...dailyTotals, 1);

  const barColors = [
    "bg-red-600 dark:bg-[#f87171]",
    "bg-amber-500 dark:bg-[#fbbf24]",
    "bg-teal-600 dark:bg-[#a6f04a]",
    "bg-emerald-600 dark:bg-[#35f2a0]",
  ];

  const slicePalette = [
    {
      stroke: "#ef4444",
      badgeCls:
        "bg-red-100 text-red-900 border-red-300 dark:bg-red-500/20 dark:text-red-200 dark:border-red-400/55",
    },
    {
      stroke: "#f59e0b",
      badgeCls:
        "bg-amber-100 text-amber-900 border-amber-300 dark:bg-amber-500/20 dark:text-amber-200 dark:border-amber-400/55",
    },
    {
      stroke: "#10b981",
      badgeCls:
        "bg-emerald-100 text-emerald-900 border-emerald-300 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/50",
    },
  ];

  return (
    <div className="mx-auto max-w-7xl px-4 pt-24 pb-14 sm:px-6 space-y-8 animate-kv-enter">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            {t.dashboard.title}
          </h1>
          <p className="mt-1 text-sm sm:text-base text-slate-700 dark:text-slate-300 max-w-2xl">
            {t.dashboard.subtitle}
          </p>
        </div>

        <Button3D
          variant="secondary"
          size="sm"
          onClick={loadDashboard}
          disabled={loading}
          className="self-start sm:self-auto"
        >
          {loading ? (
            <AppLoader variant="inline" scene="bars" label="Refreshing" className="h-4 w-4" />
          ) : (
            <RefreshCw className="h-4 w-4" />
          )}
          <span>{loading ? "Refreshing..." : "Refresh Feed"}</span>
        </Button3D>
      </div>

      {loading && (
        <AppLoader
          variant="section"
          scene="bars"
          label="Syncing Community Threat Telemetry..."
          sublabel="Updating Bengaluru KPIs, categories & live alert ticker"
        />
      )}

      {/* 4 KPI Summary Cards */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpiCards.map((kpi, idx) => {
          const Icon = kpi.Icon;
          return (
            <Card3D key={idx} variant={kpi.variant} className="p-5">
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-600 dark:text-slate-400">
                    {kpi.label}
                  </p>
                  <p className="text-2xl font-bold text-slate-900 dark:text-slate-100 leading-tight tabular-nums">
                    {kpi.value}
                  </p>
                  <p className="text-xs font-medium text-slate-700 dark:text-slate-300">
                    {kpi.sub}
                  </p>
                </div>
                <div
                  className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${kpi.iconCls}`}
                >
                  <Icon className="h-5 w-5" />
                </div>
              </div>
            </Card3D>
          );
        })}
      </section>

      {/* Data Visualizations */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <Card3D className="lg:col-span-7 p-6 sm:p-7 space-y-5">
          <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
            {t.dashboard.categoryChartTitle}
          </h2>

          <div className="space-y-5">
            {data.categories.length === 0 ? (
              <div
                data-testid="dashboard-empty-categories"
                className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-8 text-center text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-950/60 dark:text-slate-400"
              >
                No scam scans logged in the database yet. Run a scan to see live category breakdowns.
              </div>
            ) : (
              data.categories.map((cat, idx) => (
                <div key={idx} className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2 text-sm font-medium text-slate-900 dark:text-slate-100">
                    <span>{cat.name}</span>
                    <span className="tabular-nums text-slate-600 dark:text-slate-400">
                      {cat.count.toLocaleString("en-IN")} ({cat.percent}%)
                    </span>
                  </div>
                  <div className="h-3.5 w-full overflow-hidden rounded-full bg-slate-100 border border-slate-200 dark:bg-slate-800 dark:border-slate-700">
                    <div
                      className={`h-full rounded-full ${
                        barColors[idx % barColors.length]
                      } transition-all duration-1000 ease-[cubic-bezier(0.22,1,0.36,1)]`}
                      style={{ width: `${cat.percent}%` }}
                    />
                  </div>
                </div>
              ))
            )}
          </div>
        </Card3D>

        <Card3D className="lg:col-span-5 p-6 sm:p-7 flex flex-col justify-between space-y-5">
          <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
            {t.dashboard.riskChartTitle}
          </h2>

          <div className="flex flex-col sm:flex-row lg:flex-col xl:flex-row items-center gap-6">
            <div className="relative h-44 w-44 shrink-0">
              <svg viewBox="0 0 140 140" className="h-full w-full -rotate-90">
                <circle
                  cx="70"
                  cy="70"
                  r={radius}
                  fill="none"
                  stroke="rgba(148,163,184,0.22)"
                  strokeWidth="18"
                />
                {totalRiskCount > 0 &&
                  data.riskBreakdown.map((slice, idx) => {
                    const style = slicePalette[idx % slicePalette.length];
                    const dashLength = (slice.value / 100) * circumference;
                    const dashOffset = -(cumulativePercent / 100) * circumference;
                    cumulativePercent += slice.value;
                    return (
                      <circle
                        key={idx}
                        cx="70"
                        cy="70"
                        r={radius}
                        fill="none"
                        stroke={style.stroke}
                        strokeWidth="18"
                        strokeDasharray={`${dashLength} ${circumference}`}
                        strokeDashoffset={dashOffset}
                        style={{
                          filter: `drop-shadow(0 0 6px ${style.stroke})`,
                          transition: "stroke-dasharray 0.9s cubic-bezier(0.22,1,0.36,1)",
                        }}
                      />
                    );
                  })}
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                <span className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                  {data.source === "live" ? data.kpis.totalScans : "100%"}
                </span>
                <span className="text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600 dark:text-slate-400">
                  {data.source === "live"
                    ? totalRiskCount === 0
                      ? "No Scans Yet"
                      : "Live DB"
                    : "Demo"}
                </span>
              </div>
            </div>

            <div className="flex-1 w-full space-y-2.5">
              {totalRiskCount === 0 && (
                <div
                  data-testid="dashboard-empty-risk"
                  className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600 dark:border-slate-700 dark:bg-slate-950/60 dark:text-slate-400"
                >
                  No risk scans logged in the database yet. Run a scan to see live severity shares.
                </div>
              )}
              {data.riskBreakdown.map((item, idx) => {
                const style = slicePalette[idx % slicePalette.length];
                const localizedLabel =
                  item.label === "High Risk"
                    ? t.dashboard.highRiskLabel
                    : item.label === "Suspicious"
                    ? t.dashboard.suspiciousLabel
                    : t.dashboard.safeLabel;

                return (
                  <div
                    key={idx}
                    className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 dark:border-slate-700 dark:bg-slate-950/75"
                  >
                    <div className="flex items-center gap-2">
                      <span
                        className="h-3 w-3 rounded-full shrink-0"
                        style={{ backgroundColor: style.stroke }}
                      />
                      <span className="text-sm font-medium text-slate-900 dark:text-slate-100">
                        {localizedLabel}
                      </span>
                    </div>
                    <span
                      className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style.badgeCls}`}
                    >
                      {typeof item.count === "number" ? `${item.count.toLocaleString("en-IN")} (${item.value}%)` : `${item.value}%`}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </Card3D>
      </section>

      {/* Live SQLite Anonymized Scan Stats (/api/stats) */}
      {data.sqliteStats && (
        <section>
          <Card3D className="p-6 sm:p-7 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3 dark:border-slate-700">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-emerald-700 dark:text-[#35f2a0]">
                  {t.dashboardExtra?.sqliteSubtitle || "Anonymized Community Statistics"} (/api/stats)
                </p>
                <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
                  {t.dashboardExtra?.databaseTitle || "Logged Scam Activity"} ({data.sqliteStats.summary?.totalScans ?? 0} {t.dashboardExtra?.scansSuffix || "logged scans"})
                </h2>
              </div>
              <span className="rounded-full border border-emerald-300 bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-900 dark:border-emerald-400/45 dark:bg-emerald-500/15 dark:text-emerald-200">
                {(data.sqliteStats.summary?.totalScans ?? 0) === 0
                  ? "No scans logged yet"
                  : `${t.dashboardExtra?.topChannel || "Top Channel"}: ${data.sqliteStats.summary?.topScanType || "text"}`}
              </span>
            </div>

            {(data.sqliteStats.summary?.totalScans ?? 0) === 0 ? (
              <div
                data-testid="dashboard-empty-channels"
                className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-6 text-center text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-950/60 dark:text-slate-400"
              >
                No channel scan counts recorded yet. Text, URL, image, audio, call, and APK scan counts will update here automatically.
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                {(data.sqliteStats.scanTypeChart?.labels || []).map((label, idx) => (
                  <div
                    key={label}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-center dark:border-slate-700 dark:bg-slate-950/75"
                  >
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">
                      {label}
                    </p>
                    <p className="mt-1 text-2xl font-bold text-slate-900 dark:text-slate-100 tabular-nums">
                      {data.sqliteStats.scanTypeChart?.datasets?.[0]?.data?.[idx] ?? 0}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </Card3D>
        </section>
      )}

      {/* 7-Day Daily Trend Chart */}
      {trendLabels.length > 0 && (
        <section>
          <Card3D className="p-6 sm:p-7 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3 dark:border-slate-700">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-emerald-700 dark:text-[#35f2a0]">
                  {data.source === "live"
                    ? "7-Day Database Trend (/api/stats)"
                    : "7-Day Illustrative Trend (Demo Simulation)"}
                </p>
                <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
                  7-Day Scan Activity Trend
                </h2>
              </div>

              <div className="flex flex-wrap items-center gap-3 text-xs font-medium">
                {data.source !== "live" && (
                  <span className="rounded-full border border-amber-300 bg-amber-100 px-2.5 py-0.5 font-semibold text-amber-900 dark:border-amber-400/50 dark:bg-amber-500/20 dark:text-amber-200">
                    Demo Simulation
                  </span>
                )}
                <span className="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-full bg-red-500" />
                  {t.dashboard.highRiskLabel}
                </span>
                <span className="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-500" />
                  {t.dashboard.suspiciousLabel}
                </span>
                <span className="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                  {t.dashboard.safeLabel}
                </span>
              </div>
            </div>

            {totalTrendScans === 0 ? (
              <div
                data-testid="dashboard-empty-trend"
                className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-8 text-center text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-950/60 dark:text-slate-400"
              >
                No scans logged over the last 7 UTC days yet. Run a scan in Live API mode to plot daily trend bars.
              </div>
            ) : (
              <div
                data-testid="dashboard-7day-trend-chart"
                className="grid grid-cols-7 gap-2 sm:gap-4 items-end pt-4"
              >
                {trendLabels.map((dayLabel, idx) => {
                  const high = Number(trendHighData[idx] || 0);
                  const caution = Number(trendCautionData[idx] || 0);
                  const safe = Number(trendSafeData[idx] || 0);
                  const total = high + caution + safe;
                  const shortDate =
                    typeof dayLabel === "string" && /^\d{4}-\d{2}-\d{2}$/.test(dayLabel)
                      ? dayLabel.slice(5)
                      : dayLabel;

                  return (
                    <div key={dayLabel} className="flex flex-col items-center gap-2">
                      <span className="text-[11px] font-semibold tabular-nums text-slate-700 dark:text-slate-300">
                        {total}
                      </span>
                      <div
                        className="flex h-36 w-full max-w-[44px] flex-col justify-end overflow-hidden rounded-xl border border-slate-200 bg-slate-100 p-1 dark:border-slate-700 dark:bg-slate-950/80"
                        title={`${dayLabel}: ${high} High Risk, ${caution} Caution, ${safe} Safe`}
                      >
                        <div className="flex w-full flex-col justify-end h-full gap-0.5">
                          {high > 0 && (
                            <div
                              className="w-full rounded-sm bg-red-500 transition-all duration-700"
                              style={{ height: `${Math.max(4, Math.round((high / maxDailyTotal) * 100))}%` }}
                            />
                          )}
                          {caution > 0 && (
                            <div
                              className="w-full rounded-sm bg-amber-500 transition-all duration-700"
                              style={{ height: `${Math.max(4, Math.round((caution / maxDailyTotal) * 100))}%` }}
                            />
                          )}
                          {safe > 0 && (
                            <div
                              className="w-full rounded-sm bg-emerald-500 transition-all duration-700"
                              style={{ height: `${Math.max(4, Math.round((safe / maxDailyTotal) * 100))}%` }}
                            />
                          )}
                        </div>
                      </div>
                      <span className="text-[10px] sm:text-xs font-medium text-slate-600 dark:text-slate-400 tabular-nums">
                        {shortDate}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </Card3D>
        </section>
      )}

      {/* Live Community Scam Alert Ticker */}
      <section>
        <Card3D className="p-6 sm:p-7 space-y-5">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-4 dark:border-slate-700">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-red-100 border border-red-300 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-widest text-red-900 dark:bg-red-500/25 dark:border-red-400/60 dark:text-red-200">
                <span className="h-2 w-2 rounded-full bg-red-600 dark:bg-red-400 animate-ping" />
                {t.dashboard.tickerLive}
              </span>
              <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
                {t.dashboard.tickerTitle}
              </h2>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {[
                { key: "ALL", label: t.dashboardExtra?.allAlerts || "All Alerts" },
                { key: "HIGH_RISK", label: t.dashboard.highRiskLabel },
                { key: "CAUTION", label: t.dashboard.suspiciousLabel },
              ].map((btn) => (
                <button
                  key={btn.key}
                  type="button"
                  onClick={() => setRiskFilter(btn.key)}
                  className={`rounded-full px-3 py-1 text-xs font-semibold border transition-all duration-300 ${
                    riskFilter === btn.key
                      ? "bg-emerald-600 text-white border-emerald-700 dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-[#35f2a0]"
                      : "bg-slate-100 text-slate-800 border-slate-300 hover:text-slate-950 dark:bg-slate-950/75 dark:text-slate-300 dark:border-slate-700 dark:hover:text-white"
                  }`}
                >
                  {btn.label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-3">
            {filteredTicker.length === 0 ? (
              <div
                data-testid="dashboard-empty-ticker"
                className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-8 text-center text-sm text-slate-600 dark:border-slate-700 dark:bg-slate-950/60 dark:text-slate-400"
              >
                No alerts logged in the database for this filter yet.
              </div>
            ) : (
            filteredTicker.map((alert) => {
              const isHigh = alert.risk === "HIGH_RISK";
              const isSafe = alert.risk === "SAFE";
              return (
                <div
                  key={alert.id}
                  className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between rounded-2xl border border-slate-200 bg-slate-50 p-4 transition-all duration-300 hover:border-emerald-500/50 dark:border-slate-700 dark:bg-slate-950/75 dark:hover:border-emerald-400/50 animate-kv-enter"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold border ${
                          isHigh
                            ? "bg-red-100 text-red-900 border-red-300 dark:bg-red-500/20 dark:text-red-200 dark:border-red-400/55"
                            : isSafe
                            ? "bg-emerald-100 text-emerald-900 border-emerald-300 dark:bg-emerald-500/20 dark:text-emerald-200 dark:border-emerald-400/55"
                            : "bg-amber-100 text-amber-900 border-amber-300 dark:bg-amber-500/20 dark:text-amber-200 dark:border-amber-400/55"
                        }`}
                      >
                        {isHigh ? t.result.highRisk : isSafe ? t.result.safe : t.result.caution}
                      </span>
                      <span className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                        {alert.type}
                      </span>
                      <span className="inline-flex items-center gap-1 text-xs text-slate-600 dark:text-slate-400">
                        <MapPin className="h-3.5 w-3.5 text-emerald-600 dark:text-[#35f2a0]" />
                        {alert.city}
                      </span>
                    </div>
                    <p className="text-sm text-slate-700 dark:text-slate-300">{alert.summary}</p>
                    <TranslateTextButton
                      text={`${alert.type}: ${alert.summary}`}
                      testId={`ticker-translate-btn-${alert.id}`}
                      compact
                    />
                  </div>

                  <div className="flex items-center gap-1.5 text-xs font-medium text-slate-600 dark:text-slate-400 shrink-0">
                    <Clock className="h-3.5 w-3.5" />
                    <span>{alert.time}</span>
                  </div>
                </div>
              );
            })
            )}
          </div>
        </Card3D>
      </section>
    </div>
  );
}
