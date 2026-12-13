"use client";

import React from "react";
import ProcessingUnit from "@/components/ProcessingUnit";

/**
 * Reusable global loader wrappers backed by ProcessingUnit.
 * - variant="fullscreen": page-level overlay (used by app/loading.js and LoadingContext)
 * - variant="section": compact card/overlay for dashboard widgets, AI analysis, and file processing
 * - variant="inline": tiny responsive icon-sized indicator for buttons and status strips
 */
export default function AppLoader({
  variant = "section",
  label = "Processing...",
  sublabel,
  progress,
  scene = "auto",
  speed = 1,
  className = "",
}) {
  if (variant === "inline") {
    return (
      <span
        className={`inline-block h-5 w-5 shrink-0 overflow-hidden rounded-full border border-[rgba(255,45,55,0.45)] align-middle ${className}`}
      >
        <ProcessingUnit
          scene={scene}
          speed={speed}
          progress={progress}
          label={label}
          style={{ minHeight: 0, width: "100%", height: "100%" }}
        />
      </span>
    );
  }

  if (variant === "fullscreen") {
    return (
      <div
        role="status"
        aria-live="polite"
        aria-label={label}
        className={`fixed inset-0 z-[9990] flex flex-col items-center justify-center bg-[#030004] ${className}`}
      >
        <div className="relative h-full w-full">
          <ProcessingUnit
            scene={scene}
            speed={speed}
            progress={progress}
            label={label}
            style={{ minHeight: 0 }}
          />
          {label && (
            <div className="pointer-events-none absolute inset-x-0 bottom-10 flex flex-col items-center gap-1 px-4 text-center">
              <span className="rounded-full border border-[rgba(46,245,190,0.35)] bg-[rgba(3,0,4,0.82)] px-4 py-1.5 font-mono text-xs uppercase tracking-[0.22em] text-[#ebfafb] backdrop-blur-md">
                {label}
                {typeof progress === "number" ? ` · ${Math.round(progress)}%` : ""}
              </span>
              {sublabel && (
                <span className="text-[11px] text-[#9fd9bb]">{sublabel}</span>
              )}
            </div>
          )}
        </div>
      </div>
    );
  }

  // variant === "section"
  return (
    <div
      role="status"
      aria-live="polite"
      aria-label={label}
      className={`relative overflow-hidden rounded-2xl border border-slate-200 bg-slate-950 text-slate-100 dark:border-red-500/40 ${className}`}
    >
      <div className="h-52 sm:h-60 w-full">
        <ProcessingUnit
          scene={scene}
          speed={speed}
          progress={progress}
          label={label}
          style={{ minHeight: 0 }}
        />
      </div>
      {(label || sublabel) && (
        <div className="pointer-events-none absolute inset-x-0 bottom-3 flex flex-col items-center gap-1 px-4 text-center">
          <span className="rounded-full border border-[rgba(46,245,190,0.35)] bg-[rgba(3,0,4,0.82)] px-3.5 py-1 font-mono text-[11px] uppercase tracking-[0.2em] text-[#ebfafb] backdrop-blur-md">
            {label}
            {typeof progress === "number" ? ` · ${Math.round(progress)}%` : ""}
          </span>
          {sublabel && (
            <span className="text-[11px] text-[#cfeedd] bg-[rgba(3,0,4,0.72)] px-2.5 py-0.5 rounded-full">
              {sublabel}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
