"use client";

import React from "react";

/**
 * Tactile pill button supporting high-contrast Light Mode and glowing Dark Mode.
 */
export default function Button3D({
  children,
  variant = "primary",
  size = "md",
  className = "",
  disabled = false,
  type = "button",
  onClick,
  ...props
}) {
  const variants = {
    primary:
      "bg-emerald-600 text-white border-emerald-700 hover:bg-emerald-700 shadow-sm dark:bg-emerald-500/20 dark:text-slate-100 dark:border-emerald-400 dark:hover:bg-emerald-500/35 dark:hover:shadow-[0_0_24px_rgba(53,242,160,0.45)]",
    secondary:
      "bg-white text-slate-900 border-slate-300 hover:border-emerald-600 hover:bg-slate-100 shadow-sm dark:bg-slate-900/90 dark:text-slate-100 dark:border-slate-600 dark:hover:border-emerald-400 dark:hover:text-white dark:hover:shadow-[0_0_20px_rgba(53,242,160,0.28)]",
    danger:
      "bg-red-600 text-white border-red-700 hover:bg-red-700 shadow-sm dark:bg-red-600/30 dark:text-red-100 dark:border-red-400/80 dark:hover:bg-red-600/45 dark:hover:shadow-[0_0_24px_rgba(239,68,68,0.45)]",
    success:
      "bg-emerald-700 text-white border-emerald-800 hover:bg-emerald-800 shadow-sm dark:bg-emerald-500/25 dark:text-emerald-50 dark:border-emerald-400 dark:hover:bg-emerald-500/40 dark:hover:shadow-[0_0_24px_rgba(53,242,160,0.45)]",
    warning:
      "bg-amber-600 text-white border-amber-700 hover:bg-amber-700 shadow-sm dark:bg-amber-500/25 dark:text-amber-100 dark:border-amber-400/75 dark:hover:bg-amber-500/40 dark:hover:shadow-[0_0_20px_rgba(245,158,11,0.35)]",
    ghost:
      "bg-slate-100 text-slate-800 border-slate-300 hover:bg-slate-200 hover:text-slate-950 dark:bg-slate-800/70 dark:text-slate-200 dark:border-slate-700 dark:hover:bg-emerald-500/15 dark:hover:text-white dark:hover:border-emerald-400/50",
  };

  const sizes = {
    sm: "min-h-[36px] px-3.5 py-2 text-xs rounded-full",
    md: "min-h-[42px] px-5 py-2.5 text-xs sm:text-sm rounded-full",
    lg: "min-h-[48px] px-7 py-3 text-sm sm:text-base rounded-full",
  };

  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`inline-flex items-center justify-center gap-2 text-center leading-tight font-semibold tracking-wider uppercase border backdrop-blur-md transition-all duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] select-none focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:ring-offset-2 focus:ring-offset-slate-50 dark:focus:ring-emerald-300 dark:focus:ring-offset-slate-950 ${
        variants[variant] || variants.primary
      } ${sizes[size] || sizes.md} ${
        disabled
          ? "opacity-50 cursor-not-allowed"
          : "hover:-translate-y-0.5 active:translate-y-[2px]"
      } ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
