"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  ShieldAlert,
  ShieldCheck,
  PhoneCall,
  ExternalLink,
  X,
  Flag,
  Building2,
} from "lucide-react";

export const OFFICIAL_GOV_PORTALS = [
  {
    id: "ncrp",
    name: "National Cyber Crime Reporting Portal (NCRP — I4C)",
    url: "https://cybercrime.gov.in",
    displayUrl: "cybercrime.gov.in",
    agency:
      "Indian Cyber Crime Coordination Centre (I4C), Ministry of Home Affairs (MHA)",
    description:
      "File formal online complaints for Digital Arrest scams, cyber financial fraud, impersonation, and online extortion.",
    category: "Cybercrime & Digital Arrest",
    type: "web",
  },
  {
    id: "helpline-1930",
    name: "National Cyber Crime Helpline (1930)",
    url: "tel:1930",
    displayUrl: "Call 1930",
    agency:
      "Indian Cyber Crime Coordination Centre (I4C), Ministry of Home Affairs (MHA)",
    description:
      "24/7 toll-free national helpline to report live Digital Arrest extortion and freeze stolen funds from UPI/bank fraud.",
    category: "Cybercrime & Digital Arrest",
    type: "tel",
  },
  {
    id: "chakshu",
    name: "Sanchar Saathi — Chakshu",
    url: "https://sancharsaathi.gov.in/sfc/",
    displayUrl: "sancharsaathi.gov.in/sfc/",
    agency:
      "Department of Telecommunications (DoT), Ministry of Communications",
    description:
      "Report suspected fraudulent calls, SMS, and WhatsApp messages (fake Police/CBI/TRAI/KYC threats) before money is lost.",
    category: "Fraud Calls & WhatsApp",
    type: "web",
  },
  {
    id: "rbi-cms",
    name: "RBI Complaint Management System (CMS)",
    url: "https://cms.rbi.org.in",
    displayUrl: "cms.rbi.org.in",
    agency: "Reserve Bank of India (RBI)",
    description:
      "Escalate unresolved UPI, card, or digital banking fraud disputes against RBI-regulated banks, NBFCs, and payment apps to the RBI Ombudsman.",
    category: "Banking & UPI Fraud",
    type: "web",
  },
  {
    id: "rbi-sachet",
    name: "RBI Sachet Portal",
    url: "https://sachet.rbi.org.in",
    displayUrl: "sachet.rbi.org.in",
    agency:
      "Reserve Bank of India (RBI) — State Level Coordination Committee (SLCC)",
    description:
      "Report illegal loan apps, unauthorized investment/Ponzi schemes, and unregistered entities collecting public funds.",
    category: "Banking & UPI Fraud",
    type: "web",
  },
  {
    id: "cert-in",
    name: "CERT-In (Indian Computer Emergency Response Team)",
    url: "https://www.cert-in.org.in",
    displayUrl: "www.cert-in.org.in",
    agency: "Ministry of Electronics and Information Technology (MeitY)",
    description:
      "Report phishing links, malicious APK/apps, malware/ransomware, and technical cyber security incidents (also incident@cert-in.org.in / 1800-11-4949).",
    category: "Malware & Phishing",
    type: "web",
  },
  {
    id: "nch",
    name: "National Consumer Helpline (NCH)",
    url: "https://consumerhelpline.gov.in",
    displayUrl: "consumerhelpline.gov.in",
    agency: "Department of Consumer Affairs, Government of India",
    description:
      "Report e-commerce scams, fake parcel/customs delivery frauds, misleading offers, and online consumer disputes (Helpline: 1915).",
    category: "Consumer & Online Fraud",
    type: "web",
  },
  {
    id: "ksp",
    name: "Karnataka State Police (KSP / CEN Cyber Crime)",
    url: "https://ksp.karnataka.gov.in",
    displayUrl: "ksp.karnataka.gov.in",
    agency: "Karnataka State Police, Government of Karnataka",
    description:
      "Access state-level police services, Cyber/Economic/Narcotics (CEN) police station contacts, and cybercrime grievance guidance.",
    category: "State / Emergency",
    type: "web",
  },
  {
    id: "erss-112",
    name: "Emergency Response Support System (ERSS — 112)",
    url: "tel:112",
    displayUrl: "Call 112",
    webUrl: "https://112.gov.in",
    webDisplayUrl: "112.gov.in",
    agency: "Ministry of Home Affairs (MHA), Government of India",
    description:
      "Pan-India 24/7 emergency police & safety response helpline for immediate threats, coercion, or active Digital Arrest harassment.",
    category: "State / Emergency",
    type: "tel",
  },
];

const CATEGORY_ORDER = [
  "Cybercrime & Digital Arrest",
  "Fraud Calls & WhatsApp",
  "Banking & UPI Fraud",
  "Malware & Phishing",
  "Consumer & Online Fraud",
  "State / Emergency",
];

const CATEGORY_BADGE_STYLES = {
  "Cybercrime & Digital Arrest":
    "border-red-300 bg-red-50 text-red-800 dark:border-red-400/50 dark:bg-red-500/20 dark:text-red-200",
  "Fraud Calls & WhatsApp":
    "border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-400/50 dark:bg-amber-500/20 dark:text-amber-200",
  "Banking & UPI Fraud":
    "border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-400/50 dark:bg-emerald-500/20 dark:text-[#35f2a0]",
  "Malware & Phishing":
    "border-teal-300 bg-teal-50 text-teal-800 dark:border-teal-400/50 dark:bg-teal-500/20 dark:text-teal-200",
  "Consumer & Online Fraud":
    "border-sky-300 bg-sky-50 text-sky-800 dark:border-sky-400/50 dark:bg-sky-500/20 dark:text-sky-200",
  "State / Emergency":
    "border-rose-300 bg-rose-50 text-rose-800 dark:border-rose-400/50 dark:bg-rose-500/20 dark:text-rose-200",
};

export default function GovReportModal({
  buttonLabel = "Report",
  className = "",
  variant = "danger",
  buttonTestId = "digital-arrest-report-btn",
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [mounted, setMounted] = useState(false);
  const closeBtnRef = useRef(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!isOpen) return;

    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const handleKeyDown = (event) => {
      if (event.key === "Escape") {
        setIsOpen(false);
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    closeBtnRef.current?.focus();

    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [isOpen]);

  const groupedPortals = useMemo(() => {
    return CATEGORY_ORDER.map((category) => ({
      category,
      items: OFFICIAL_GOV_PORTALS.filter((item) => item.category === category),
    })).filter((group) => group.items.length > 0);
  }, []);

  const buttonVariants = {
    danger:
      "border-red-700 bg-red-600 text-white shadow-sm hover:bg-red-700 focus:ring-red-400 dark:border-red-400/80 dark:bg-red-600/90 dark:text-white dark:shadow-[0_0_22px_rgba(239,68,68,0.4)] dark:hover:bg-red-500",
    contrast:
      "border-white/80 bg-white text-red-700 shadow-sm hover:bg-red-50 focus:ring-emerald-400 dark:border-[#35f2a0]/75 dark:bg-slate-950/90 dark:text-[#35f2a0] dark:shadow-[0_0_20px_rgba(53,242,160,0.28)] dark:hover:bg-slate-900",
  };

  const baseButtonClasses =
    "inline-flex min-h-[44px] items-center justify-center gap-2 rounded-full border px-5 py-2.5 text-center leading-tight text-xs sm:text-sm font-bold uppercase tracking-wider hover:-translate-y-0.5 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-white dark:focus:ring-offset-slate-950 transition-all duration-300";

  const modalContent =
    isOpen && mounted
      ? createPortal(
          <div
            data-testid="gov-report-modal-backdrop"
            onClick={(e) => {
              if (e.target === e.currentTarget) {
                setIsOpen(false);
              }
            }}
            className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-md animate-kv-enter"
          >
            <div
              role="dialog"
              aria-modal="true"
              aria-labelledby="gov-report-modal-title"
              data-testid="gov-report-modal"
              onClick={(e) => e.stopPropagation()}
              className="relative flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 border-b-[3px] border-b-emerald-500/60 bg-white text-slate-900 shadow-2xl dark:border-slate-700 dark:border-b-emerald-400/60 dark:bg-slate-900 dark:text-slate-100 dark:shadow-[0_0_48px_rgba(16,185,129,0.22)]"
            >
              {/* Modal Header */}
              <div className="flex items-start justify-between gap-4 border-b border-slate-200 bg-slate-50/90 px-5 py-4 sm:px-6 sm:py-5 dark:border-slate-800 dark:bg-slate-950/80">
                <div className="space-y-1.5">
                  <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-100 px-3 py-0.5 text-[11px] font-bold uppercase tracking-[0.18em] text-emerald-900 dark:border-emerald-400/45 dark:bg-emerald-500/15 dark:text-[#35f2a0]">
                    <ShieldCheck className="h-3.5 w-3.5" />
                    <span>Official Government Portals</span>
                  </div>
                  <h2
                    id="gov-report-modal-title"
                    className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100"
                  >
                    Report Cybercrime &amp; Digital Arrest Scams
                  </h2>
                  <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300">
                    Verified official Indian Government reporting portals (.gov.in
                    / .org.in) and 24/7 emergency helplines.
                  </p>
                </div>

                <button
                  ref={closeBtnRef}
                  type="button"
                  onClick={() => setIsOpen(false)}
                  aria-label="Close official government portals modal"
                  data-testid="gov-report-modal-close"
                  className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border border-slate-300 bg-white text-slate-700 hover:border-red-400 hover:bg-red-50 hover:text-red-700 focus:outline-none focus:ring-2 focus:ring-emerald-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-red-400/70 dark:hover:bg-red-500/20 dark:hover:text-red-200 transition-colors"
                >
                  <X className="h-5 w-5 shrink-0" />
                </button>
              </div>

              {/* Scrollable Body */}
              <div className="flex-1 overflow-y-auto px-5 py-5 sm:px-6 space-y-6">
                {/* Immediate 24/7 Emergency Helplines */}
                <div className="rounded-2xl border border-red-300 bg-red-50/90 p-4 sm:p-5 dark:border-red-500/50 dark:bg-red-950/45">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div className="space-y-1">
                      <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.18em] text-red-800 dark:text-red-300">
                        <ShieldAlert className="h-4 w-4" />
                        <span>Immediate 24/7 Emergency Helplines</span>
                      </p>
                      <p className="text-xs sm:text-sm text-red-950/90 dark:text-red-100/90">
                        On a live Digital Arrest threat call or just lost money?
                        Hang up immediately and dial a national helpline.
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2.5 shrink-0">
                      <a
                        href="tel:1930"
                        data-testid="gov-report-call-1930"
                        className="inline-flex min-h-[40px] items-center justify-center gap-2 rounded-full border border-red-700 bg-red-600 px-4 py-2 text-center leading-tight whitespace-nowrap text-xs font-bold uppercase tracking-wider text-white shadow-sm hover:bg-red-700 dark:border-red-300/70 dark:bg-red-600 dark:hover:bg-red-500 transition-all"
                      >
                        <PhoneCall className="h-4 w-4 shrink-0 animate-pulse" />
                        <span>Call 1930 (Cyber)</span>
                      </a>
                      <a
                        href="tel:112"
                        data-testid="gov-report-call-112"
                        className="inline-flex min-h-[40px] items-center justify-center gap-2 rounded-full border border-red-400 bg-white px-4 py-2 text-center leading-tight whitespace-nowrap text-xs font-bold uppercase tracking-wider text-red-800 hover:bg-red-100 dark:border-red-400/60 dark:bg-slate-950/85 dark:text-red-200 dark:hover:bg-red-900/50 transition-all"
                      >
                        <PhoneCall className="h-4 w-4 shrink-0" />
                        <span>Call 112 (Police)</span>
                      </a>
                    </div>
                  </div>
                </div>

                {/* Grouped Official Portals */}
                {groupedPortals.map((group) => (
                  <div key={group.category} className="space-y-3">
                    <div className="flex items-center justify-between gap-2 border-b border-slate-200 pb-2 dark:border-slate-800">
                      <h3 className="text-xs sm:text-sm font-bold uppercase tracking-[0.16em] text-slate-700 dark:text-slate-300">
                        {group.category}
                      </h3>
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                          CATEGORY_BADGE_STYLES[group.category] ||
                          CATEGORY_BADGE_STYLES["Cybercrime & Digital Arrest"]
                        }`}
                      >
                        {group.items.length}{" "}
                        {group.items.length === 1 ? "Official Resource" : "Official Resources"}
                      </span>
                    </div>

                    <div className="grid grid-cols-1 gap-3">
                      {group.items.map((portal) => (
                        <div
                          key={portal.id}
                          className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-slate-50/80 p-4 transition-colors hover:border-emerald-500/60 dark:border-slate-700/80 dark:bg-slate-950/70 dark:hover:border-emerald-400/55 sm:flex-row sm:items-start sm:justify-between"
                        >
                          <div className="space-y-1.5 min-w-0">
                            <div className="flex flex-wrap items-center gap-2">
                              <h4 className="text-sm sm:text-base font-bold text-slate-900 dark:text-slate-100">
                                {portal.name}
                              </h4>
                              <span
                                className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${
                                  CATEGORY_BADGE_STYLES[portal.category] ||
                                  CATEGORY_BADGE_STYLES["Cybercrime & Digital Arrest"]
                                }`}
                              >
                                {portal.category}
                              </span>
                            </div>

                            <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-800 dark:text-[#35f2a0]">
                              <Building2 className="h-3.5 w-3.5 shrink-0" />
                              <span>{portal.agency}</span>
                            </p>

                            <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                              {portal.description}
                            </p>
                          </div>

                          <div className="flex flex-wrap items-center gap-2 shrink-0 sm:flex-col sm:items-end">
                            {portal.type === "tel" ? (
                              <>
                                <a
                                  href={portal.url}
                                  className="inline-flex min-h-[38px] items-center justify-center gap-1.5 rounded-full border border-red-700 bg-red-600 px-4 py-2 text-center leading-tight whitespace-nowrap text-xs font-semibold uppercase tracking-wider text-white hover:bg-red-700 dark:border-red-400/75 dark:bg-red-600/85 dark:hover:bg-red-500 transition-colors"
                                >
                                  <PhoneCall className="h-3.5 w-3.5 shrink-0" />
                                  <span>{portal.displayUrl}</span>
                                </a>
                                {portal.webUrl && (
                                  <a
                                    href={portal.webUrl}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex min-h-[34px] items-center justify-center gap-1.5 rounded-full border border-slate-300 bg-white px-3.5 py-1.5 text-center leading-tight whitespace-nowrap text-xs font-semibold text-slate-800 hover:border-emerald-600 hover:text-emerald-800 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-200 dark:hover:border-[#35f2a0] dark:hover:text-[#35f2a0] transition-colors"
                                  >
                                    <span>{portal.webDisplayUrl}</span>
                                    <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                                  </a>
                                )}
                              </>
                            ) : (
                              <a
                                href={portal.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex min-h-[38px] items-center justify-center gap-1.5 rounded-full border border-emerald-700 bg-emerald-600 px-4 py-2 text-center leading-tight whitespace-nowrap text-xs font-semibold tracking-wider text-white hover:bg-emerald-700 dark:border-emerald-400/75 dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:hover:bg-emerald-500/35 transition-colors"
                              >
                                <span>{portal.displayUrl}</span>
                                <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                              </a>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>

              {/* Modal Footer */}
              <div className="flex flex-col gap-3 border-t border-slate-200 bg-slate-50/90 px-5 py-3.5 sm:flex-row sm:items-center sm:justify-between sm:px-6 dark:border-slate-800 dark:bg-slate-950/80">
                <p className="text-xs text-slate-600 dark:text-slate-400">
                  Tip: Report spam calls/SMS to TRAI via short code{" "}
                  <span className="font-semibold text-slate-900 dark:text-slate-200">
                    1909
                  </span>
                  . No real Police, CBI, ED, or Court conducts arrests on video
                  call.
                </p>
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  className="inline-flex min-h-[36px] shrink-0 items-center justify-center rounded-full border border-slate-300 bg-white px-4 py-1.5 text-center leading-none text-xs font-semibold uppercase tracking-wider text-slate-800 hover:border-slate-400 hover:bg-slate-100 dark:border-slate-600 dark:bg-slate-900 dark:text-slate-200 dark:hover:border-emerald-400/60 dark:hover:text-white transition-colors"
                >
                  Close
                </button>
              </div>
            </div>
          </div>,
          document.body
        )
      : null;

  return (
    <>
      <button
        type="button"
        data-testid={buttonTestId}
        aria-haspopup="dialog"
        aria-expanded={isOpen}
        onClick={() => setIsOpen(true)}
        className={`${baseButtonClasses} ${
          buttonVariants[variant] || buttonVariants.danger
        } ${className}`.trim()}
      >
        <Flag className="h-4 w-4 shrink-0" />
        <span>{buttonLabel}</span>
      </button>
      {modalContent}
    </>
  );
}
