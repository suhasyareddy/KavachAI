"use client";

import React from "react";

/**
 * Shared light-slate (daylight) / deep-slate-navy (dark mode) backdrop across all routes.
 */
export default function CyberBackdrop() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-slate-50 transition-colors duration-300 dark:bg-slate-950"
    >
      {/* Drifting emerald & lime-green auroras */}
      <div
        className="kv-bg-aurora absolute -left-[12%] top-[4%] h-[36vh] w-[48vw] rounded-full opacity-15 blur-[85px] dark:opacity-30"
        style={{
          background: "radial-gradient(closest-side, #10b981, transparent)",
        }}
      />
      <div
        className="kv-bg-aurora-alt absolute -bottom-[8%] -right-[10%] h-[34vh] w-[46vw] rounded-full opacity-15 blur-[90px] dark:opacity-25"
        style={{
          background: "radial-gradient(closest-side, #0ea5e9, transparent)",
        }}
      />

      {/* Subtle vignette / scanline overlay visible mainly in dark mode */}
      <div
        className="absolute inset-0 opacity-0 dark:opacity-100 transition-opacity duration-300"
        style={{
          background:
            "radial-gradient(ellipse at center, transparent 45%, #020617 105%), repeating-linear-gradient(0deg, rgba(16, 185, 129, 0.025) 0 1px, transparent 1px 3px)",
        }}
      />
    </div>
  );
}
