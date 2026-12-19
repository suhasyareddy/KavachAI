"use client";

import React from "react";
import Link from "next/link";
import { PhoneCall, ExternalLink } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";

export default function Footer() {
  const { t } = useLanguage();

  return (
    <footer className="relative z-10 border-t border-slate-200 bg-white/95 backdrop-blur-md text-slate-700 transition-colors duration-300 dark:border-emerald-500/20 dark:bg-slate-950/95 dark:text-slate-300">
      <div className="mx-auto max-w-7xl px-4 pt-8 pb-28 sm:px-6 sm:pb-24">
        <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
          <div className="space-y-2 max-w-2xl">
            <div className="flex items-center gap-2 text-slate-900 dark:text-slate-100 font-semibold tracking-wider text-sm uppercase">
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.8"
                aria-hidden="true"
                className="text-emerald-600 dark:text-[#35f2a0]"
              >
                <circle cx="12" cy="12" r="10" />
                <circle cx="12" cy="12" r="5" />
                <circle cx="12" cy="12" r="1.6" fill="currentColor" />
              </svg>
              <span>
                {t.brand.name} — {t.brand.tagline}
              </span>
            </div>
            <p className="text-sm text-emerald-700 dark:text-emerald-300 font-medium">
              {t.footer.emergency}
            </p>
            <p className="text-xs text-slate-600 dark:text-slate-400">{t.footer.note}</p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <a
              href="tel:1930"
              className="inline-flex min-h-[36px] items-center justify-center gap-2 rounded-full bg-red-600 px-4 py-2 text-center text-xs font-semibold leading-none whitespace-nowrap uppercase tracking-wider text-white border border-red-700 hover:bg-red-700 dark:bg-red-600/30 dark:text-red-100 dark:border-red-400/75 dark:hover:bg-red-600/50 transition-all"
            >
              <PhoneCall className="h-3.5 w-3.5 shrink-0" />
              <span>1930 Helpline</span>
            </a>
            <a
              href="https://cybercrime.gov.in"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[36px] items-center justify-center gap-1.5 rounded-full bg-slate-100 px-4 py-2 text-center text-xs font-semibold leading-none whitespace-nowrap uppercase tracking-wider text-slate-900 border border-slate-300 hover:border-emerald-600 dark:bg-slate-900 dark:text-slate-100 dark:border-emerald-500/30 dark:hover:border-emerald-400 transition-all"
            >
              <span>cybercrime.gov.in</span>
              <ExternalLink className="h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-[#35f2a0]" />
            </a>
            <Link
              href="/learn"
              className="inline-flex min-h-[36px] items-center justify-center rounded-full bg-slate-100 px-4 py-2 text-center text-xs font-semibold leading-none whitespace-nowrap uppercase tracking-wider text-slate-800 border border-slate-300 hover:border-emerald-600 dark:bg-slate-900 dark:text-slate-200 dark:border-slate-700 dark:hover:border-emerald-400 transition-all"
            >
              {t.nav.learn}
            </Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
