"use client";

import React from "react";

/**
 * High-contrast 3D card supporting crisp daylight Light Mode and deep-slate Dark Mode.
 */
export default function Card3D({
  children,
  className = "",
  variant = "default",
  interactive = false,
  onClick,
  ...props
}) {
  const variantStyles = {
    default:
      "bg-white border-slate-200 border-b-slate-300 text-slate-900 shadow-sm dark:bg-slate-900/90 dark:border-slate-700/80 dark:border-b-emerald-500/40 dark:text-slate-100 dark:shadow-cyber",
    indigo:
      "bg-teal-50/90 border-teal-200 border-b-teal-300 text-slate-900 shadow-sm dark:bg-slate-900/90 dark:border-teal-400/40 dark:border-b-emerald-400/60 dark:text-slate-100 dark:shadow-[0_0_24px_rgba(20,184,166,0.18)]",
    danger:
      "bg-red-50 border-red-300 border-b-red-400 text-red-950 shadow-sm dark:bg-red-950/65 dark:border-red-500/55 dark:border-b-red-500/80 dark:text-red-50 dark:shadow-[0_0_28px_rgba(239,68,68,0.22)]",
    warning:
      "bg-amber-50 border-amber-300 border-b-amber-400 text-amber-950 shadow-sm dark:bg-amber-950/60 dark:border-amber-400/55 dark:border-b-amber-500/80 dark:text-amber-50 dark:shadow-[0_0_26px_rgba(245,158,11,0.18)]",
    success:
      "bg-emerald-50 border-emerald-300 border-b-emerald-400 text-emerald-950 shadow-sm dark:bg-emerald-950/60 dark:border-emerald-400/55 dark:border-b-emerald-400/80 dark:text-emerald-50 dark:shadow-[0_0_28px_rgba(16,185,129,0.22)]",
    dark:
      "bg-slate-100 border-slate-300 border-b-slate-400 text-slate-900 shadow-sm dark:bg-slate-950/90 dark:border-slate-700 dark:border-b-emerald-500/35 dark:text-slate-100 dark:shadow-cyber",
  };

  const interactionClasses = interactive
    ? "cursor-pointer hover:-translate-y-1 hover:shadow-md dark:hover:shadow-cyber-glow active:translate-y-0.5"
    : "hover:border-slate-300 dark:hover:border-emerald-400/50";

  return (
    <div
      onClick={onClick}
      className={`rounded-2xl border border-b-[3px] backdrop-blur-md transition-all duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
        variantStyles[variant] || variantStyles.default
      } ${interactionClasses} ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
