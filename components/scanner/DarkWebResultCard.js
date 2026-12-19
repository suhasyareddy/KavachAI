"use client";

import React, { useEffect, useState } from "react";
import {
  ShieldAlert,
  ShieldCheck,
  AlertTriangle,
  Database,
  KeyRound,
  Sparkles,
  CheckCircle2,
  Volume2,
  Square,
  RotateCcw,
  Lock,
  Globe,
} from "lucide-react";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import TranslateTextButton from "@/components/TranslateTextButton";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import { speakWarningAudio, stopWarningAudio } from "@/lib/api";

/**
 * Displays dark web breach scan results: breach count, leaked data badges, and Groq AI safety advice.
 */
export default function DarkWebResultCard({ result, t, onReset }) {
  const { lang } = useLanguage();
  const { mode } = useAppMode();
  const { isSpeaking: globalIsSpeaking, registerGuide, clearGuide } =
    useVoiceAssistant();
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [showAllBreaches, setShowAllBreaches] = useState(false);

  const dw = t.darkwebResult;
  const isPasswordCheck = result?.checkType === "password";
  const displayCount = isPasswordCheck
    ? Number(result?.pwnedCount ?? result?.breachCount ?? 0)
    : Number(result?.breachCount ?? 0);
  const formattedCount = displayCount.toLocaleString();
  const cardTitle = isPasswordCheck ? dw.passwordTitle || dw.title : dw.title;
  const countHeading = isPasswordCheck
    ? dw.passwordCountLabel || "Times Found in Breaches"
    : dw.breachCountLabel;
  const risk = result?.riskLevel || "Low";
  const riskLabelText =
    risk === "High" ? dw.riskHigh : risk === "Medium" ? dw.riskMedium : dw.riskLow;

  const spokenText = result
    ? `${cardTitle}. ${riskLabelText}. ${formattedCount} ${countHeading}. ${
        result.summary
      } ${
        result.recoverySteps?.length
          ? `${dw.recoveryStepsTitle}: ` + result.recoverySteps.join(" ")
          : ""
      }`.trim()
    : "";

  useEffect(() => {
    if (!result || !spokenText) return undefined;
    const guideId = `darkweb-${result.analyzedAt || "active"}`;
    registerGuide({
      id: guideId,
      text: spokenText,
      language: lang || result.language || "en",
    });
    return () => {
      clearGuide(guideId);
    };
  }, [result, spokenText, lang, registerGuide, clearGuide]);

  useEffect(() => {
    if (!globalIsSpeaking && isSpeaking) {
      setIsSpeaking(false);
    }
  }, [globalIsSpeaking, isSpeaking]);

  useEffect(() => {
    setShowAllBreaches(false);
    return () => {
      stopWarningAudio();
      setIsSpeaking(false);
    };
  }, [result]);

  if (!result) return null;

  const riskConfig =
    risk === "High"
      ? {
          variant: "danger",
          label: dw.riskHigh,
          Icon: ShieldAlert,
          badgeCls:
            "bg-red-100 text-red-900 border-red-400 dark:bg-red-500/25 dark:text-red-200 dark:border-red-400/65",
          countCls: "text-red-700 dark:text-red-300",
        }
      : risk === "Medium"
      ? {
          variant: "warning",
          label: dw.riskMedium,
          Icon: AlertTriangle,
          badgeCls:
            "bg-amber-100 text-amber-900 border-amber-400 dark:bg-amber-500/20 dark:text-amber-200 dark:border-amber-400/65",
          countCls: "text-amber-700 dark:text-amber-300",
        }
      : {
          variant: "success",
          label: dw.riskLow,
          Icon: ShieldCheck,
          badgeCls:
            "bg-emerald-100 text-emerald-900 border-emerald-400 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/60",
          countCls: "text-emerald-700 dark:text-[#35f2a0]",
        };

  const RiskIcon = riskConfig.Icon;
  const breaches = Array.isArray(result.breaches) ? result.breaches : [];
  const visibleBreaches = showAllBreaches ? breaches : breaches.slice(0, 18);
  const leakedTypes = Array.isArray(result.exposedDataTypes)
    ? result.exposedDataTypes
    : [];

  const handleToggleSpeech = () => {
    if (isSpeaking) {
      stopWarningAudio();
      setIsSpeaking(false);
      return;
    }

    speakWarningAudio({
      text: spokenText,
      language: lang || result.language || "en",
      mode,
      onStart: () => setIsSpeaking(true),
      onEnd: () => setIsSpeaking(false),
    });
  };

  const isCriticalField = (field) =>
    /password|credit|bank|financial|government|ssn|aadhaar|token|otp|pin/i.test(
      field
    );

  return (
    <Card3D
      variant={riskConfig.variant}
      className="p-6 sm:p-8 animate-kv-enter"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4 dark:border-slate-700/80">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-slate-600 dark:text-slate-400">
            {cardTitle}
          </p>
          <h3 className="mt-0.5 text-xl sm:text-2xl font-bold text-slate-900 dark:text-slate-100 break-all">
            {isPasswordCheck
              ? dw.passwordExposedHeader || "Password Privacy Check"
              : result.email}
          </h3>
          {isPasswordCheck && result.sha1Prefix && (
            <p className="mt-1 text-xs font-mono text-emerald-700 dark:text-[#35f2a0]">
              {dw.sha1PrefixLabel || "SHA-1 Prefix Checked"}: {result.sha1Prefix}*****
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1 text-xs font-bold uppercase tracking-wider ${riskConfig.badgeCls}`}
          >
            <RiskIcon className="h-3.5 w-3.5" />
            <span>{riskConfig.label}</span>
          </span>
        </div>
      </div>

      {(result.isDemoData || result.source === "demo") && (
        <div className="mt-4 flex items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3.5 text-xs sm:text-sm text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-600 dark:text-amber-300" />
          <span>
            {t.scanner?.demoBannerNote ||
              "Simulated Demo Result: No live HaveIBeenPwned or XposedOrNot servers were contacted in Demo Mode. Switch to Live API in the top bar to check real breach records."}
          </span>
        </div>
      )}

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Breach Count Summary Panel */}
        <div className="lg:col-span-4 space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 text-center shadow-sm dark:border-slate-700 dark:bg-slate-950/80">
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full border border-slate-200 bg-slate-50 dark:border-slate-700 dark:bg-slate-900">
              <Database className={`h-6 w-6 ${riskConfig.countCls}`} />
            </div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-600 dark:text-slate-400">
              {countHeading}
            </p>
            <p
              data-testid="darkweb-breach-count"
              className={`mt-2 text-4xl sm:text-5xl font-extrabold tracking-tight ${riskConfig.countCls}`}
            >
              {formattedCount}
            </p>
            {result.pastesCount > 0 && (
              <p className="mt-2 text-xs font-medium text-amber-700 dark:text-amber-200">
                {dw.pastesLabel}: {result.pastesCount}
              </p>
            )}
            {displayCount === 0 && (
              <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">
                {isPasswordCheck
                  ? dw.passwordCleanStatus || "Found 0 times in known public password breaches."
                  : dw.cleanStatus}
              </p>
            )}
          </div>

          <div className="flex items-start gap-2 rounded-xl border border-slate-200 bg-white p-3 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-950/75 dark:text-slate-300">
            <Lock className="h-4 w-4 shrink-0 text-emerald-600 dark:text-[#35f2a0] mt-0.5" />
            <span>
              {isPasswordCheck
                ? t.scanner.passwordPrivacyNote
                : t.scanner.darkwebPrivacyNote}
            </span>
          </div>
        </div>

        {/* Leaked Data Badges, Sources & Groq AI Safety Advice */}
        <div className="lg:col-span-8 space-y-5">
          <div>
            <h4 className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-800 dark:text-slate-200">
              <KeyRound className="h-4 w-4 text-amber-600 dark:text-amber-300" />
              <span>{dw.leakedDataTitle}</span>
            </h4>
            {leakedTypes.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {leakedTypes.map((item, idx) => {
                  const critical = isCriticalField(item);
                  return (
                    <span
                      key={idx}
                      className={`inline-flex items-center rounded-full border px-3 py-1 text-xs sm:text-sm font-medium ${
                        critical
                          ? "border-red-300 bg-red-100 text-red-900 dark:border-red-400/55 dark:bg-red-500/20 dark:text-red-200"
                          : "border-amber-300 bg-amber-100 text-amber-950 dark:border-amber-400/50 dark:bg-amber-500/20 dark:text-amber-100"
                      }`}
                    >
                      {item}
                    </span>
                  );
                })}
              </div>
            ) : (
              <p className="text-sm text-slate-700 dark:text-slate-300">{dw.noLeakedData}</p>
            )}
          </div>

          {breaches.length > 0 && (
            <div>
              <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-800 dark:text-slate-200">
                <Globe className="h-4 w-4 text-emerald-600 dark:text-[#35f2a0]" />
                <span>
                  {dw.breachSourcesTitle} ({breaches.length})
                </span>
              </h4>
              <div className="flex flex-wrap gap-1.5">
                {visibleBreaches.map((source, idx) => (
                  <span
                    key={idx}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200"
                  >
                    {source}
                  </span>
                ))}
                {breaches.length > 18 && (
                  <button
                    type="button"
                    onClick={() => setShowAllBreaches((prev) => !prev)}
                    className="rounded-lg border border-emerald-600/40 bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-900 hover:bg-emerald-200 dark:border-emerald-400/50 dark:bg-emerald-500/15 dark:text-[#35f2a0] dark:hover:bg-emerald-500/25 transition-colors"
                  >
                    {showAllBreaches
                      ? dw.showFewerBreaches
                      : `${dw.showAllBreaches} (${breaches.length})`}
                  </button>
                )}
              </div>
            </div>
          )}

          {/* Groq AI Risk Summary */}
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2.5 shadow-sm dark:border-slate-700 dark:bg-slate-950/75">
            <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-[#35f2a0]">
              <Sparkles className="h-3.5 w-3.5" />
              <span>{dw.aiAdviceTitle}</span>
            </h4>
            <p className="text-sm sm:text-base leading-relaxed text-slate-900 dark:text-slate-100">
              {result.summary}
            </p>
            <TranslateTextButton
              text={result.summary}
              testId="darkweb-translate-btn"
              compact
            />
          </div>

          {/* 3 Actionable Recovery Steps */}
          {result.recoverySteps && result.recoverySteps.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-900/80">
              <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-emerald-300">
                {dw.recoveryStepsTitle}
              </h4>
              <ul className="space-y-2.5">
                {result.recoverySteps.map((step, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2.5 text-sm text-slate-900 dark:text-slate-100"
                  >
                    <CheckCircle2 className="h-4 w-4 mt-0.5 shrink-0 text-emerald-600 dark:text-[#35f2a0]" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Button3D
              variant={isSpeaking ? "warning" : "primary"}
              onClick={handleToggleSpeech}
            >
              {isSpeaking ? (
                <>
                  <Square className="h-4 w-4 fill-current" />
                  <span>{t.result.stopListenBtn}</span>
                </>
              ) : (
                <>
                  <Volume2 className="h-4 w-4" />
                  <span>{t.result.listenBtn}</span>
                </>
              )}
            </Button3D>

            {onReset && (
              <Button3D variant="secondary" onClick={onReset}>
                <RotateCcw className="h-4 w-4" />
                <span>{t.result.scanAnother}</span>
              </Button3D>
            )}
          </div>
        </div>
      </div>
    </Card3D>
  );
}
