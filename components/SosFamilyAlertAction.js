"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  ExternalLink,
  Loader2,
  MessageCircle,
  UserPlus,
} from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import {
  formatDisplayPhone,
  getSavedTrustedFamily,
  saveTrustedFamily,
  sendSosAlert,
  speakWarningAudio,
} from "@/lib/api";

/**
 * Reusable 1-tap "Alert Family Now" SOS trigger + inline quick-setup & Twilio/WhatsApp status banner.
 * Shared cleanly between /sos and High-Risk ScanResultCard banners.
 */
export default function SosFamilyAlertAction({
  scamType = "Suspected Cyber Scam",
  userName = "Your Family Member",
  buttonLabel,
  buttonTestId = "alert-family-btn",
  buttonClassName = "",
  speakOnSent = true,
  autoTrigger = false,
  compact = false,
}) {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();

  const [savedFamily, setSavedFamily] = useState({ name: "", phone: "" });
  const [showQuickSetup, setShowQuickSetup] = useState(false);
  const [quickName, setQuickName] = useState("");
  const [quickPhone, setQuickPhone] = useState("");
  const [quickError, setQuickError] = useState("");

  const [isSending, setIsSending] = useState(false);
  const [alertResult, setAlertResult] = useState(null);
  const autoTriggeredRef = useRef(false);

  const syncFamily = useCallback(() => {
    const current = getSavedTrustedFamily();
    setSavedFamily(current);
    if (current.name) setQuickName(current.name);
    if (current.phone) {
      setQuickPhone(
        current.phone.startsWith("91") && current.phone.length === 12
          ? current.phone.slice(2)
          : current.phone
      );
    }
  }, []);

  useEffect(() => {
    syncFamily();
    window.addEventListener("kavach:trusted-family-updated", syncFamily);
    return () => {
      window.removeEventListener("kavach:trusted-family-updated", syncFamily);
    };
  }, [syncFamily]);

  const dispatchSosForContact = useCallback(
    async (contact) => {
      if (!contact?.phone || isSending) return;
      setIsSending(true);
      setAlertResult(null);
      try {
        const res = await sendSosAlert({
          familyPhone: contact.phone,
          userName,
          scamType,
          language: lang,
          mode,
        });
        const displayRecipient =
          contact.name || formatDisplayPhone(contact.phone) || "Family";
        setAlertResult({
          ...res,
          recipientName: displayRecipient,
        });

        if (res.status === "sent") {
          if (speakOnSent && t.sos?.sentReassuranceSpeech) {
            speakWarningAudio({
              text: t.sos.sentReassuranceSpeech,
              language: lang,
              mode,
            });
          }
        } else if (res.wa_url && typeof window !== "undefined") {
          window.open(res.wa_url, "_blank", "noopener,noreferrer");
        }
      } finally {
        setIsSending(false);
      }
    },
    [isSending, userName, scamType, lang, mode, speakOnSent, t.sos]
  );

  useEffect(() => {
    if (!autoTrigger) {
      autoTriggeredRef.current = false;
      return;
    }
    if (autoTrigger && !autoTriggeredRef.current && savedFamily.phone) {
      autoTriggeredRef.current = true;
      dispatchSosForContact(savedFamily);
    }
  }, [autoTrigger, savedFamily, dispatchSosForContact]);

  const handlePrimaryClick = () => {
    setQuickError("");
    const current = getSavedTrustedFamily();
    if (!current.phone) {
      setShowQuickSetup((prev) => !prev);
      return;
    }
    dispatchSosForContact(current);
  };

  const handleQuickSaveAndSend = (e) => {
    e.preventDefault();
    setQuickError("");
    const saved = saveTrustedFamily({ name: quickName, phone: quickPhone });
    if (!saved) {
      setQuickError(t.sos.contactInvalidMsg);
      return;
    }
    setSavedFamily(saved);
    setShowQuickSetup(false);
    dispatchSosForContact(saved);
  };

  const finalLabel = isSending
    ? t.sos.sendingSosBtn || "Sending WhatsApp SOS..."
    : buttonLabel || t.sos.whatsappAlertBtn || "Alert Family Now";

  const targetSuffix = savedFamily.phone
    ? ` (${savedFamily.name || formatDisplayPhone(savedFamily.phone)})`
    : "";

  return (
    <div className={compact ? "space-y-2.5" : "space-y-3"}>
      <button
        type="button"
        onClick={handlePrimaryClick}
        disabled={isSending}
        data-testid={buttonTestId}
        className={
          buttonClassName ||
          "inline-flex min-h-[44px] items-center justify-center gap-2 rounded-full bg-emerald-600 px-5 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-emerald-300/70 shadow-[0_0_24px_rgba(16,185,129,0.35)] hover:bg-emerald-500 disabled:opacity-60 transition-all duration-300"
        }
      >
        {isSending ? (
          <Loader2 className="h-4 w-4 shrink-0 animate-spin" />
        ) : (
          <MessageCircle className="h-4 w-4 shrink-0" />
        )}
        <span className="leading-tight">
          {finalLabel}
          {!isSending ? targetSuffix : ""}
        </span>
      </button>

      {/* Inline Quick Setup Drawer if Trusted Family isn't saved yet */}
      {showQuickSetup && (
        <form
          onSubmit={handleQuickSaveAndSend}
          data-testid="sos-quick-setup-form"
          className="rounded-2xl border border-slate-200 bg-white p-4 space-y-3 text-left shadow-md dark:border-slate-700 dark:bg-slate-900"
        >
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
            <UserPlus className="h-4 w-4 text-emerald-600 dark:text-[#35f2a0]" />
            <span>{t.sos.trustedTitle}</span>
          </p>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <input
              type="text"
              value={quickName}
              onChange={(e) => setQuickName(e.target.value)}
              placeholder={t.sos.trustedNamePlaceholder || "e.g., Amma / Priya"}
              aria-label={t.sos.trustedNameLabel || "Trusted Family Member Name"}
              className="rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs sm:text-sm text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-400"
            />
            <input
              type="tel"
              value={quickPhone}
              onChange={(e) => {
                setQuickPhone(e.target.value);
                if (quickError) setQuickError("");
              }}
              placeholder={t.sos.trustedPlaceholder}
              aria-label={t.sos.trustedLabel}
              className="rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs sm:text-sm text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100 dark:placeholder:text-slate-400"
            />
          </div>
          {quickError && (
            <p className="text-xs font-medium text-red-700 dark:text-red-300">
              {quickError}
            </p>
          )}
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="submit"
              className="inline-flex min-h-[36px] items-center justify-center gap-1.5 rounded-full bg-emerald-600 px-4 py-2 text-center leading-tight text-xs font-semibold uppercase tracking-wider text-white hover:bg-emerald-700 transition-colors"
            >
              <MessageCircle className="h-3.5 w-3.5 shrink-0" />
              <span>Save & Alert Family Now</span>
            </button>
            <button
              type="button"
              onClick={() => setShowQuickSetup(false)}
              className="inline-flex min-h-[36px] items-center justify-center rounded-full border border-slate-300 px-3.5 py-2 text-center leading-none text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* Sent Confirmation Badge or Fallback WhatsApp Link */}
      {alertResult && alertResult.status === "sent" && (
        <div
          role="status"
          data-testid="sos-sent-badge"
          className="inline-flex items-center gap-2 rounded-2xl border border-emerald-400 bg-emerald-100 px-4 py-2.5 text-xs sm:text-sm font-bold text-emerald-950 shadow-sm dark:border-emerald-400/70 dark:bg-emerald-500/20 dark:text-emerald-100"
        >
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700 dark:text-[#35f2a0]" />
          <span>
            Instant WhatsApp SOS Sent to {alertResult.recipientName}!
          </span>
        </div>
      )}

      {alertResult && alertResult.status === "fallback" && (
        <div
          role="status"
          data-testid="sos-fallback-banner"
          className="flex flex-wrap items-center gap-2.5 rounded-2xl border border-amber-300 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950 dark:border-amber-400/50 dark:bg-amber-950/60 dark:text-amber-100"
        >
          <span className="font-medium">{alertResult.detail}</span>
          <a
            href={alertResult.wa_url}
            target="_blank"
            rel="noopener noreferrer"
            data-testid="sos-fallback-link"
            className="inline-flex min-h-[30px] items-center justify-center gap-1 rounded-full bg-emerald-600 px-3 py-1 text-center leading-tight text-[11px] font-semibold uppercase tracking-wider text-white hover:bg-emerald-500 transition-colors"
          >
            <span>{t.sos.openFallbackBtn || "Open WhatsApp Fallback Link"}</span>
            <ExternalLink className="h-3 w-3 shrink-0" />
          </a>
        </div>
      )}
    </div>
  );
}
