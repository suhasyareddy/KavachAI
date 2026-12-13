"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ScanSearch,
  ShieldAlert,
  BarChart3,
  GraduationCap,
  BookOpen,
  LogIn,
  Menu,
  X,
  Sun,
  Moon,
} from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useTheme } from "@/context/ThemeContext";

export default function Navbar() {
  const pathname = usePathname();
  const { lang, setLang, t, languages } = useLanguage();
  const { mode, setMode, backendStatus } = useAppMode();
  const { theme, toggleTheme, mounted } = useTheme();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems = [
    { href: "/", label: t.nav.scanner, icon: ScanSearch },
    { href: "/sos", label: t.nav.sos, icon: ShieldAlert },
    { href: "/dashboard", label: t.nav.dashboard, icon: BarChart3 },
    { href: "/learn", label: t.nav.learn, icon: GraduationCap },
    { href: "/about", label: t.nav.about, icon: BookOpen },
    { href: "/login", label: t.nav.login, icon: LogIn },
  ];

  const isOnline = mode === "live" && backendStatus === "online";
  const isDark = !mounted || theme === "dark";

  return (
    <header className="fixed top-0 left-0 right-0 z-50 border-b border-slate-200 bg-white/90 text-slate-900 backdrop-blur-md transition-colors duration-300 dark:border-emerald-500/20 dark:bg-slate-950/85 dark:text-slate-100">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-[4vw]">
        {/* Left: Concentric radar logo & brand */}
        <Link
          href="/"
          className="flex items-center gap-2.5 shrink-0 group focus:outline-none"
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            aria-hidden="true"
            className="text-emerald-600 dark:text-[#35f2a0] transition-transform duration-300 group-hover:scale-110"
          >
            <circle cx="12" cy="12" r="10" />
            <circle cx="12" cy="12" r="5.5" />
            <circle cx="12" cy="12" r="1.7" fill="currentColor" />
          </svg>
          <div className="leading-tight">
            <div className="flex items-center gap-2">
              <span className="text-sm sm:text-base font-semibold tracking-[0.18em] uppercase text-slate-900 dark:text-slate-100">
                {t.brand.name}
              </span>
              <button
                type="button"
                onClick={(e) => {
                  e.preventDefault();
                  setMode(mode === "live" ? "demo" : "live");
                }}
                title="Toggle Demo / Live FastAPI mode"
                className={`hidden sm:inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-widest border transition-all duration-300 ${
                  isOnline
                    ? "bg-emerald-50 text-emerald-800 border-emerald-300 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-400/50"
                    : mode === "live"
                    ? "bg-amber-50 text-amber-800 border-amber-300 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-400/45"
                    : "bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800/80 dark:text-slate-200 dark:border-slate-700"
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    isOnline
                      ? "bg-emerald-600 dark:bg-[#35f2a0]"
                      : mode === "live"
                      ? "bg-amber-500"
                      : "bg-slate-500 dark:bg-slate-400"
                  }`}
                />
                {mode === "live" ? t.nav.liveMode : t.nav.demoMode}
              </button>
            </div>
          </div>
        </Link>

        {/* Center: Navigation Links */}
        <nav className="hidden lg:flex items-center gap-1 rounded-full bg-slate-100/90 p-1 border border-slate-200 dark:bg-slate-900/85 dark:border-emerald-500/20">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-semibold tracking-wider uppercase transition-all duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                  active
                    ? "bg-emerald-600 text-white border border-emerald-600 shadow-sm dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/50 dark:shadow-[0_0_16px_rgba(53,242,160,0.25)]"
                    : "text-slate-700 border border-transparent hover:text-slate-950 hover:bg-slate-200/75 dark:text-slate-200 dark:hover:text-white dark:hover:bg-slate-800"
                }`}
              >
                <Icon className="h-3.5 w-3.5 shrink-0" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Right: Language Toggle + Theme Toggle + Pulsing SOS CTA */}
        <div className="flex items-center gap-2 sm:gap-2.5">
          <div
            role="group"
            aria-label="Language selector"
            className="hidden md:flex items-center rounded-full bg-slate-100 p-1 border border-slate-200 dark:bg-slate-900/90 dark:border-emerald-500/25"
          >
            {languages.map((item) => {
              const isSelected = lang === item.code;
              return (
                <button
                  key={item.code}
                  type="button"
                  onClick={() => setLang(item.code)}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition-all duration-300 ${
                    isSelected
                      ? "bg-emerald-600 text-white shadow-sm dark:bg-[#35f2a0] dark:text-slate-950 dark:shadow-[0_0_12px_rgba(53,242,160,0.5)]"
                      : "text-slate-700 hover:text-slate-950 dark:text-slate-300 dark:hover:text-white"
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>

          {/* Sun / Moon Theme Toggle */}
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={isDark ? "Switch to Light Mode" : "Switch to Dark Mode"}
            title={isDark ? "Switch to Light (Daylight) Mode" : "Switch to Dark Mode"}
            data-testid="theme-toggle-btn"
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-slate-300 bg-white text-slate-800 shadow-sm transition-all duration-200 hover:border-emerald-600 hover:bg-slate-100 hover:text-emerald-700 focus:outline-none focus:ring-2 focus:ring-emerald-500 dark:border-emerald-500/35 dark:bg-slate-900 dark:text-amber-300 dark:hover:border-emerald-400 dark:hover:bg-slate-800 dark:hover:text-amber-200"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <Link
            href="/sos"
            onClick={() => {
              if (typeof window !== "undefined") {
                window.dispatchEvent(new Event("kavach:sos-trigger"));
              }
            }}
            className="inline-flex items-center gap-1.5 rounded-full bg-red-600 px-3.5 py-1.5 text-[11px] sm:text-xs font-semibold tracking-wider uppercase text-white border border-red-700 animate-sos-pulse hover:bg-red-700 dark:bg-red-600/30 dark:text-red-100 dark:border-red-400/75 dark:hover:bg-red-600/50 transition-all duration-300 whitespace-nowrap"
          >
            <span>{t.nav.sosButton}</span>
          </Link>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-label="Toggle navigation menu"
            className="inline-flex lg:hidden items-center justify-center rounded-full border border-slate-300 bg-white p-2 text-slate-900 hover:border-emerald-600 dark:border-emerald-500/30 dark:bg-slate-900 dark:text-slate-100 dark:hover:border-emerald-400 transition-colors"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Smooth Mobile Drawer */}
      <div
        className={`lg:hidden kv-smooth-collapse ${mobileOpen ? "open" : ""}`}
      >
        <div>
          <div className="border-t border-slate-200 bg-white/95 px-4 py-4 space-y-3 dark:border-emerald-500/20 dark:bg-slate-950/95">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {navItems.map((item) => {
                const Icon = item.icon;
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={`flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-xs font-semibold uppercase tracking-wider border transition-all duration-200 ${
                      active
                        ? "bg-emerald-600 text-white border-emerald-600 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/50"
                        : "bg-slate-50 text-slate-800 border-slate-200 hover:border-emerald-600 dark:bg-slate-900 dark:text-slate-200 dark:border-slate-700 dark:hover:border-emerald-400"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <div className="flex flex-wrap items-center gap-1 rounded-full bg-slate-100 p-1 border border-slate-200 dark:bg-slate-900 dark:border-emerald-500/25">
                {languages.map((item) => {
                  const isSelected = lang === item.code;
                  return (
                    <button
                      key={item.code}
                      type="button"
                      onClick={() => setLang(item.code)}
                      className={`rounded-full px-3 py-1 text-xs font-semibold transition-all ${
                        isSelected
                          ? "bg-emerald-600 text-white dark:bg-[#35f2a0] dark:text-slate-950"
                          : "text-slate-700 hover:text-slate-950 dark:text-slate-300 dark:hover:text-white"
                      }`}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={toggleTheme}
                  aria-label={isDark ? "Switch to Light Mode" : "Switch to Dark Mode"}
                  className="inline-flex items-center gap-1.5 rounded-full border border-slate-300 bg-white px-3 py-1 text-xs font-semibold text-slate-800 dark:border-emerald-500/30 dark:bg-slate-900 dark:text-slate-100"
                >
                  {isDark ? <Sun className="h-3.5 w-3.5 text-amber-400" /> : <Moon className="h-3.5 w-3.5" />}
                  <span>{isDark ? "Light" : "Dark"}</span>
                </button>

                <button
                  type="button"
                  onClick={() => setMode(mode === "live" ? "demo" : "live")}
                  className="rounded-full border border-slate-300 bg-white px-3 py-1 text-xs font-semibold text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                >
                  {mode === "live" ? t.nav.liveMode : t.nav.demoMode}
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
