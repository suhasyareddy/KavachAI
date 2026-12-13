"use client";

import React from "react";
import { Radio, Cpu, RefreshCw } from "lucide-react";
import AppLoader from "@/components/AppLoader";
import { useAppMode } from "@/context/AppModeContext";
import { useLanguage } from "@/context/LanguageContext";

export default function ModeStatusStrip({ className = "" }) {
  const { mode, setMode, backendStatus, recheckBackend } = useAppMode();
  const { t } = useLanguage();

  const isLive = mode === "live";
  const isOnline = backendStatus === "online";
  const isChecking = backendStatus === "checking";

  return (
    <div
      className={`rounded-2xl border border-slate-200 bg-white px-4 py-2.5 text-xs shadow-sm backdrop-blur-md transition-colors dark:border-emerald-500/25 dark:bg-slate-900/85 ${className}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-slate-800 dark:text-slate-200">
          {isLive ? (
            <Radio
              className={`h-4 w-4 shrink-0 ${
                isOnline
                  ? "text-emerald-600 dark:text-[#35f2a0]"
                  : "text-amber-600 dark:text-amber-400"
              }`}
            />
          ) : (
            <Cpu className="h-4 w-4 shrink-0 text-emerald-600 dark:text-[#35f2a0]" />
          )}
          <span className="font-semibold text-slate-900 dark:text-slate-100">
            {isLive ? t.modeBanner.liveLabel : t.modeBanner.demoLabel}:
          </span>
          <span className="text-slate-600 dark:text-slate-300">
            {isLive
              ? isOnline
                ? t.modeBanner.liveConnected
                : t.modeBanner.liveFallback
              : t.modeBanner.demoDesc}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {isLive && (
            <button
              type="button"
              onClick={recheckBackend}
              disabled={isChecking}
              className="inline-flex items-center gap-1 rounded-full border border-slate-300 bg-slate-50 px-3 py-1 font-semibold text-slate-800 hover:border-emerald-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:border-emerald-400 transition-colors disabled:opacity-50"
            >
              {isChecking ? (
                <AppLoader variant="inline" label={t.modeBanner.recheck} className="h-3.5 w-3.5" />
              ) : (
                <RefreshCw className="h-3 w-3" />
              )}
              <span>{t.modeBanner.recheck}</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setMode(isLive ? "demo" : "live")}
            className="inline-flex items-center gap-1 rounded-full border border-emerald-600/40 bg-emerald-50 px-3 py-1 font-semibold text-emerald-800 hover:bg-emerald-100 dark:border-emerald-400/50 dark:bg-emerald-500/15 dark:text-emerald-300 dark:hover:bg-emerald-500/25 transition-all"
          >
            {isLive ? t.modeBanner.switchToDemo : t.modeBanner.switchToLive}
          </button>
        </div>
      </div>
    </div>
  );
}
