"use client";

import React from "react";
import { ShieldCheck, AlertTriangle, ShieldAlert } from "lucide-react";

/**
 * Animated SVG traffic-light risk gauge styled cleanly for Light and Dark modes.
 */
export default function RiskGauge({ riskLevel, score = 0, labels }) {
  const normalized = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 56;
  const circumference = Math.PI * radius;
  const strokeDashoffset = circumference - (normalized / 100) * circumference;

  const palette = {
    SAFE: {
      stroke: "#10b981",
      track: "rgba(16, 185, 129, 0.2)",
      badgeBg:
        "bg-emerald-100 text-emerald-900 border-emerald-400 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/60",
      text: "text-emerald-700 dark:text-[#35f2a0]",
      label: labels?.safe || "SAFE",
      Icon: ShieldCheck,
    },
    CAUTION: {
      stroke: "#f59e0b",
      track: "rgba(245, 158, 11, 0.2)",
      badgeBg:
        "bg-amber-100 text-amber-900 border-amber-400 dark:bg-amber-500/20 dark:text-amber-300 dark:border-amber-400/60",
      text: "text-amber-700 dark:text-amber-300",
      label: labels?.caution || "CAUTION",
      Icon: AlertTriangle,
    },
    HIGH_RISK: {
      stroke: "#ef4444",
      track: "rgba(239, 68, 68, 0.22)",
      badgeBg:
        "bg-red-100 text-red-900 border-red-400 dark:bg-red-500/25 dark:text-red-200 dark:border-red-400/70",
      text: "text-red-700 dark:text-red-400",
      label: labels?.highRisk || "HIGH RISK",
      Icon: ShieldAlert,
    },
  };

  const current = palette[riskLevel] || palette.CAUTION;
  const Icon = current.Icon;

  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 p-5 shadow-inner dark:border-slate-700 dark:bg-slate-950/80">
      <div className="relative flex flex-col items-center">
        <svg
          viewBox="0 0 140 82"
          className="w-44 h-28 overflow-visible"
          aria-label={`Risk score ${normalized} out of 100`}
        >
          <path
            d="M 14 70 A 56 56 0 0 1 126 70"
            fill="none"
            stroke={current.track}
            strokeWidth="12"
            strokeLinecap="round"
          />
          <path
            d="M 14 70 A 56 56 0 0 1 126 70"
            fill="none"
            stroke={current.stroke}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            style={{
              filter: `drop-shadow(0 0 8px ${current.stroke})`,
              transition:
                "stroke-dashoffset 0.9s cubic-bezier(0.22, 1, 0.36, 1)",
            }}
          />
        </svg>

        <div className="absolute bottom-1 flex flex-col items-center">
          <span
            className={`text-3xl font-bold tracking-tight tabular-nums ${current.text}`}
          >
            {normalized}%
          </span>
          <span className="text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-600 dark:text-slate-400">
            {labels?.confidence || "Threat Score"}
          </span>
        </div>
      </div>

      <div
        className={`mt-4 inline-flex items-center gap-1.5 rounded-full border px-4 py-1.5 text-xs font-semibold uppercase tracking-widest ${current.badgeBg}`}
      >
        <Icon className="h-4 w-4" />
        <span>{current.label}</span>
      </div>
    </div>
  );
}
