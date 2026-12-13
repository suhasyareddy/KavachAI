"use client";

import React from "react";
import { Shield, PhoneCall, ExternalLink } from "lucide-react";

const CATEGORY_ACTION_SPECS = {
  digital_arrest: [
    { key: "call1930", href: "tel:1930", type: "tel", priority: "urgent" },
    {
      key: "cybercrimePortal",
      href: "https://cybercrime.gov.in",
      type: "external",
      priority: "official",
    },
  ],
  cybercrime_attack: [
    { key: "call1930", href: "tel:1930", type: "tel", priority: "urgent" },
    {
      key: "cybercrimePortal",
      href: "https://cybercrime.gov.in",
      type: "external",
      priority: "official",
    },
    {
      key: "karnatakaCyberPortal",
      href: "https://ksp.karnataka.gov.in",
      type: "external",
      priority: "official",
    },
  ],
  spam_call: [
    {
      key: "sancharSaathi",
      href: "https://sancharsaathi.gov.in/sfc",
      type: "external",
      priority: "primary",
    },
    {
      key: "call1930IfMoneyLost",
      href: "tel:1930",
      type: "tel",
      priority: "urgent",
    },
  ],
  bank_otp: [
    {
      key: "call1930Freeze",
      href: "tel:1930",
      type: "tel",
      priority: "urgent",
    },
    { key: "rbi14448", href: "tel:14448", type: "tel", priority: "primary" },
    {
      key: "rbiSachet",
      href: "https://sachet.rbi.org.in",
      type: "external",
      priority: "official",
    },
    {
      key: "rbiCms",
      href: "https://cms.rbi.org.in",
      type: "external",
      priority: "official",
    },
  ],
};

const PRIORITY_BUTTON_CLASSES = {
  urgent:
    "border-red-700 bg-red-600 text-white hover:bg-red-700 dark:border-red-400/70 dark:bg-red-600/85 dark:text-white dark:hover:bg-red-500 dark:shadow-[0_0_20px_rgba(239,68,68,0.35)]",
  primary:
    "border-emerald-700 bg-emerald-600 text-white hover:bg-emerald-700 dark:border-[#35f2a0] dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:hover:bg-emerald-500/35 dark:shadow-[0_0_18px_rgba(53,242,160,0.28)]",
  official:
    "border-slate-300 bg-white text-slate-900 hover:border-emerald-600 hover:text-emerald-800 dark:border-cyan-400/45 dark:bg-slate-900/90 dark:text-cyan-200 dark:hover:border-[#35f2a0] dark:hover:text-[#35f2a0]",
};

export default function GovernmentActionCard({ categoryHint, govtActions }) {
  const safeKey = CATEGORY_ACTION_SPECS[categoryHint]
    ? categoryHint
    : "cybercrime_attack";
  const ga = govtActions || {};
  const categoryCopy = ga.categories?.[safeKey] || {};
  const buttonLabels = ga.buttons || {};
  const actionItems = CATEGORY_ACTION_SPECS[safeKey];

  return (
    <div
      data-testid="govt-action-card"
      data-category={safeKey}
      className="rounded-2xl border-2 border-emerald-400/75 bg-emerald-50/90 p-4 sm:p-5 space-y-3 shadow-sm dark:border-emerald-400/55 dark:bg-slate-950/90 dark:shadow-[0_0_24px_rgba(53,242,160,0.12)]"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <p className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-800 dark:text-[#35f2a0]">
            <Shield className="h-4 w-4 shrink-0" />
            <span>{ga.badge || "Official Government Action & Helpline"}</span>
          </p>
          <h4 className="text-sm sm:text-base font-bold text-slate-900 dark:text-slate-100">
            {categoryCopy.title || "Immediate Official Reporting Channels"}
          </h4>
          {categoryCopy.subtitle && (
            <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
              {categoryCopy.subtitle}
            </p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-2.5 pt-1">
        {actionItems.map((item) => {
          const isExternal = item.type === "external";
          const Icon = isExternal ? ExternalLink : PhoneCall;
          const label = buttonLabels[item.key] || item.href;

          return (
            <a
              key={item.key}
              href={item.href}
              {...(isExternal
                ? { target: "_blank", rel: "noopener noreferrer" }
                : {})}
              className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs sm:text-sm font-semibold transition-all duration-300 hover:-translate-y-0.5 ${
                PRIORITY_BUTTON_CLASSES[item.priority]
              }`}
            >
              <Icon className="h-3.5 w-3.5 shrink-0" />
              <span>{label}</span>
            </a>
          );
        })}
      </div>
    </div>
  );
}
