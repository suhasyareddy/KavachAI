"use client";

import React, { useEffect, useState } from "react";
import {
  Volume2,
  Square,
  Share2,
  Flag,
  CheckCircle2,
  RotateCcw,
  Sparkles,
  Server,
  Cpu,
  ShieldAlert,
  Link2,
  FileText,
  Smartphone,
  PhoneCall,
  CreditCard,
} from "lucide-react";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import RiskGauge from "@/components/scanner/RiskGauge";
import SosFamilyAlertAction from "@/components/SosFamilyAlertAction";
import TranslateTextButton from "@/components/TranslateTextButton";
import GovernmentActionCard from "@/components/scanner/GovernmentActionCard";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import { speakWarningAudio, stopWarningAudio } from "@/lib/api";

export default function ScanResultCard({ result, t, onReset }) {
  const { lang } = useLanguage();
  const { mode } = useAppMode();
  const { isSpeaking: globalIsSpeaking, registerGuide, clearGuide } =
    useVoiceAssistant();
  const [isSpeaking, setIsSpeaking] = useState(false);

  const riskLabel = result
    ? result.riskLevel === "HIGH_RISK"
      ? t.result.highRisk
      : result.riskLevel === "CAUTION"
      ? t.result.caution
      : t.result.safe
    : "";

  const spokenText = result
    ? `${riskLabel}. ${result.category}. ${result.explanation} ${
        result.recommendedActions?.length
          ? result.recommendedActions.join(" ")
          : ""
      }`.trim()
    : "";

  useEffect(() => {
    if (!result || !spokenText) return undefined;
    const guideId = `scan-${result.analyzedAt || "active"}`;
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
    return () => {
      stopWarningAudio();
      setIsSpeaking(false);
    };
  }, [result]);

  if (!result) return null;

  const cardVariantMap = {
    SAFE: "success",
    CAUTION: "warning",
    HIGH_RISK: "danger",
  };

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

  const whatsappText = encodeURIComponent(
    `⚠️ KavachAI Scam Alert (${riskLabel} - ${result.score}%)\nCategory: ${result.category}\n\n${result.explanation}\n\nStay safe! Report cyber fraud at 1930 or cybercrime.gov.in`
  );
  const whatsappUrl = `https://wa.me/?text=${whatsappText}`;

  const sourceBadge =
    result.source === "live"
      ? {
          label: t.result.sourceLive,
          Icon: Server,
          cls: "bg-emerald-100 text-emerald-900 border-emerald-400 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-400/50",
        }
      : result.source === "fallback"
      ? {
          label: t.result.sourceFallback,
          Icon: Cpu,
          cls: "bg-amber-100 text-amber-900 border-amber-400 dark:bg-amber-500/15 dark:text-amber-300 dark:border-amber-400/50",
        }
      : {
          label: t.result.sourceDemo,
          Icon: Sparkles,
          cls: "bg-teal-100 text-teal-900 border-teal-400 dark:bg-teal-500/15 dark:text-teal-200 dark:border-teal-400/45",
        };

  const SourceIcon = sourceBadge.Icon;

  return (
    <Card3D
      variant={cardVariantMap[result.riskLevel] || "default"}
      className="p-6 sm:p-8 animate-kv-enter"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4 dark:border-slate-700/80">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em] text-slate-600 dark:text-slate-400">
            {t.result.title}
          </p>
          <h3 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-slate-100">
            {result.category}
          </h3>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-4">
          <RiskGauge
            riskLevel={result.riskLevel}
            score={result.score}
            labels={t.result}
          />
        </div>

        <div className="lg:col-span-8 space-y-5">
          {result.redFlags && result.redFlags.length > 0 && (
            <div>
              <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-800 dark:text-slate-200">
                <Flag className="h-4 w-4 text-red-600 dark:text-red-400" />
                <span>{t.result.redFlagsTitle}</span>
              </h4>
              <div className="flex flex-wrap gap-2">
                {result.redFlags.map((flag, idx) => (
                  <span
                    key={idx}
                    className="inline-flex items-center rounded-full border border-red-300 bg-red-100 px-3 py-1 text-xs sm:text-sm font-medium text-red-900 dark:border-red-400/50 dark:bg-red-500/20 dark:text-red-200"
                  >
                    🚩 {flag}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2.5 shadow-sm dark:border-slate-700 dark:bg-slate-950/75">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-[#35f2a0]">
              {t.result.explanationTitle}
            </h4>
            <p className="text-sm sm:text-base leading-relaxed text-slate-900 dark:text-slate-100">
              {result.explanation}
            </p>
            <TranslateTextButton
              text={`${result.category || ""}. ${result.explanation || ""}`}
              testId="scan-result-translate-btn"
              compact
            />
          </div>

          {result.securityFlags && result.securityFlags.length > 0 && (
            <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 dark:border-amber-400/45 dark:bg-amber-950/45">
              <h4 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-amber-900 dark:text-amber-300">
                <ShieldAlert className="h-4 w-4" />
                <span>{t.resultExtra?.evasionTitle || "Evasion & Security Signals Caught"}</span>
              </h4>
              <div className="flex flex-wrap gap-2">
                {result.securityFlags.map((flag, idx) => (
                  <span
                    key={idx}
                    className="inline-flex items-center rounded-full border border-amber-300 bg-amber-100 px-3 py-1 text-xs font-medium text-amber-950 dark:border-amber-400/50 dark:bg-amber-500/20 dark:text-amber-100"
                  >
                    {flag}
                  </span>
                ))}
              </div>
            </div>
          )}

          {result.callInspection && result.callInspection.rawInput && (
            <div
              data-testid="call-inspection-card"
              className="rounded-2xl border border-slate-200 bg-white p-4 space-y-3 shadow-sm dark:border-slate-700 dark:bg-slate-950/75"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-[#5df0d0]">
                  <PhoneCall className="h-4 w-4" />
                  <span>{t.resultExtra?.callTitle || "Telecom & Caller Verification"}</span>
                </h4>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                    result.callInspection.isValid
                      ? "border-emerald-300 bg-emerald-100 text-emerald-900 dark:border-emerald-400/50 dark:bg-emerald-500/20 dark:text-emerald-200"
                      : "border-red-300 bg-red-100 text-red-900 dark:border-red-400/50 dark:bg-red-500/20 dark:text-red-200"
                  }`}
                >
                  {result.callInspection.isValid
                    ? t.resultExtra?.validLabel || "Valid Telecom Number"
                    : t.resultExtra?.invalidLabel || "Invalid / Fake Number"}
                </span>
              </div>

              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 text-xs">
                <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                  <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    {t.resultExtra?.callRegion || "Country / Region"}
                  </span>
                  <span className="font-semibold text-slate-900 dark:text-slate-100">
                    {result.callInspection.countryOrRegion || "Unknown"}{" "}
                    {result.callInspection.countryCode
                      ? `(${result.callInspection.countryCode})`
                      : ""}
                  </span>
                </div>

                <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                  <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    {t.resultExtra?.callCarrier || "Carrier"}
                  </span>
                  <span className="font-semibold text-slate-900 dark:text-slate-100">
                    {result.callInspection.carrier || "Unknown"}
                  </span>
                </div>

                <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                  <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    {t.resultExtra?.callType || "Number Type"}
                  </span>
                  <span className="font-semibold text-slate-900 dark:text-slate-100">
                    {result.callInspection.numberType || "Unknown"}
                  </span>
                </div>

                <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                  <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    {t.resultExtra?.callReports || "Community Reports"}
                  </span>
                  <span className="font-semibold text-slate-900 dark:text-slate-100">
                    {result.callInspection.communityReportCount ?? 0}{" "}
                    {t.resultExtra?.reportsSuffix || "report(s) on KavachAI"}
                  </span>
                </div>
              </div>
            </div>
          )}

          {result.bankSmsInspection &&
            (result.bankSmsInspection.senderInput ||
              result.bankSmsInspection.matchedHeader ||
              result.bankSmsInspection.isPersonalMobileNumber ||
              result.bankSmsInspection.upiCollectTrapDetected) && (
              <div
                data-testid="bank-sms-inspection-card"
                className="rounded-2xl border border-slate-200 bg-white p-4 space-y-3 shadow-sm dark:border-slate-700 dark:bg-slate-950/75"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-[#5df0d0]">
                    <CreditCard className="h-4 w-4" />
                    <span>
                      {t.resultExtra?.bankSmsTitle ||
                        "Indian Banking SMS & TRAI DLT Verification"}
                    </span>
                  </h4>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
                      result.bankSmsInspection.isOfficialDltHeader &&
                      !result.bankSmsInspection.isPersonalMobileNumber
                        ? "border-emerald-300 bg-emerald-100 text-emerald-900 dark:border-emerald-400/50 dark:bg-emerald-500/20 dark:text-emerald-200"
                        : "border-red-300 bg-red-100 text-red-900 dark:border-red-400/50 dark:bg-red-500/20 dark:text-red-200"
                    }`}
                  >
                    {result.bankSmsInspection.isPersonalMobileNumber
                      ? t.resultExtra?.mobileSenderBadge ||
                        "10-Digit Mobile (High-Risk Red Flag)"
                      : result.bankSmsInspection.isOfficialDltHeader
                      ? t.resultExtra?.officialDltBadge ||
                        "Official 6-Char TRAI DLT Header"
                      : t.resultExtra?.unverifiedHeaderBadge ||
                        "Unverified / Non-Bank Sender"}
                  </span>
                </div>

                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                    <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      {t.resultExtra?.bankHeaderLabel || "SMS Sender Header / ID"}
                    </span>
                    <span className="font-semibold text-slate-900 dark:text-slate-100">
                      {result.bankSmsInspection.matchedHeader ||
                        result.bankSmsInspection.senderInput ||
                        "Not Specified"}
                    </span>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                    <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      {t.resultExtra?.bankIssuerLabel || "Matched Bank / Issuer"}
                    </span>
                    <span className="font-semibold text-slate-900 dark:text-slate-100">
                      {result.bankSmsInspection.matchedBankName ||
                        (result.bankSmsInspection.isPersonalMobileNumber
                          ? "Personal Mobile Number"
                          : "Unregistered")}
                    </span>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                    <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      {t.resultExtra?.bankDltRuleLabel || "TRAI DLT Rule Status"}
                    </span>
                    <span className="font-semibold text-slate-900 dark:text-slate-100">
                      {result.bankSmsInspection.isPersonalMobileNumber
                        ? t.resultExtra?.dltMobileFlagText ||
                          "Banks NEVER send OTPs from 10-digit mobile numbers"
                        : result.bankSmsInspection.isOfficialDltHeader
                        ? t.resultExtra?.dltValidText ||
                          "Matches registered Indian banking DLT format"
                        : t.resultExtra?.unverifiedHeaderBadge ||
                          "Unverified / Non-Bank Sender"}
                    </span>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 dark:border-slate-700 dark:bg-slate-900">
                    <span className="block text-[10px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      {t.resultExtra?.bankUpiTrapLabel || "UPI Collect / PIN Trap"}
                    </span>
                    <span
                      className={`font-semibold ${
                        result.bankSmsInspection.upiCollectTrapDetected
                          ? "text-red-700 dark:text-red-300"
                          : "text-emerald-700 dark:text-emerald-300"
                      }`}
                    >
                      {result.bankSmsInspection.upiCollectTrapDetected
                        ? t.resultExtra?.upiTrapDetectedText || "Trap Detected"
                        : t.resultExtra?.upiTrapNoneText ||
                          "No UPI collect trap cues found"}
                    </span>
                  </div>
                </div>
              </div>
            )}

          {result.layers?.rules?.urlInspections &&
            result.layers.rules.urlInspections.length > 0 && (
              <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2 shadow-sm dark:border-slate-700 dark:bg-slate-950/75">
                <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-[#5df0d0]">
                  <Link2 className="h-4 w-4" />
                  <span>{t.resultExtra?.urlTitle || "URL Redirect & Destination Inspection"}</span>
                </h4>
                <div className="space-y-2">
                  {result.layers.rules.urlInspections.map((item, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800 break-all dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                    >
                      <p className="font-semibold text-slate-900 dark:text-slate-100">
                        {item.chainSummary || `${item.originalUrl} -> ${item.finalUrl}`}
                      </p>
                      {item.urlhausStatus && item.urlhausStatus !== "unchecked" && (
                        <p className="mt-1 text-[11px] text-slate-600 dark:text-slate-400">
                          URLhaus check: {item.urlhausStatus}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

          {(result.extractedText || result.ocrWarning || result.transcript || result.packageName) && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-3 shadow-sm dark:border-slate-700 dark:bg-slate-950/75">
              {result.ocrWarning && (
                <div className="rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-200">
                  {result.ocrWarning}
                </div>
              )}
              {result.extractedText && (
                <div className="space-y-2">
                  <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                    <FileText className="h-3.5 w-3.5 text-emerald-600 dark:text-[#35f2a0]" />
                    <span>{t.resultExtra?.ocrTitle || "Text Read From Screenshot"}</span>
                  </h4>
                  <p className="text-xs sm:text-sm text-slate-800 dark:text-slate-200 whitespace-pre-wrap">
                    {result.extractedText}
                  </p>
                  <TranslateTextButton text={result.extractedText} testId="ocr-translate-btn" compact />
                </div>
              )}

              {result.transcript && (
                <div className="space-y-2">
                  <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                    <Volume2 className="h-3.5 w-3.5 text-emerald-600 dark:text-[#35f2a0]" />
                    <span>
                      {t.resultExtra?.audioTitle || "Audio Transcript"}
                      {result.detectedLanguage
                        ? ` (${result.detectedLanguage})`
                        : ""}
                    </span>
                  </h4>
                  <p className="text-xs sm:text-sm text-slate-800 dark:text-slate-200 whitespace-pre-wrap">
                    {result.transcript}
                  </p>
                  <TranslateTextButton text={result.transcript} testId="audio-translate-btn" compact />
                </div>
              )}

              {result.packageName && (
                <div>
                  <h4 className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                    <Smartphone className="h-3.5 w-3.5 text-emerald-600 dark:text-[#35f2a0]" />
                    <span>
                      APK Manifest: {result.packageName}
                      {result.verdict ? ` (${result.verdict})` : ""}
                    </span>
                  </h4>
                  {result.dangerousPermissions?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {result.dangerousPermissions.map((perm, idx) => (
                        <span
                          key={idx}
                          className="rounded-full border border-red-300 bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-900 dark:border-red-400/50 dark:bg-red-500/20 dark:text-red-200"
                        >
                          {perm.shortName || perm.permission}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {result.recommendedActions && result.recommendedActions.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-900/80">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-emerald-300 mb-2">
                {t.result.actionTitle}
              </h4>
              <ul className="space-y-2">
                {result.recommendedActions.map((step, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-2 text-sm text-slate-900 dark:text-slate-100"
                  >
                    <CheckCircle2 className="h-4 w-4 mt-0.5 shrink-0 text-emerald-600 dark:text-[#35f2a0]" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <GovernmentActionCard
            categoryHint={result.categoryHint}
            govtActions={t.govtActions}
          />

          {result.riskLevel === "HIGH_RISK" && (
            <div
              data-testid="high-risk-sos-banner"
              className="rounded-2xl border border-red-300 bg-red-50/90 p-4 space-y-2.5 dark:border-red-400/55 dark:bg-red-950/55"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h4 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-red-900 dark:text-red-200">
                  <ShieldAlert className="h-4 w-4 text-red-600 dark:text-red-400" />
                  <span>{t.resultExtra?.sosBoxTitle || "Emergency Family WhatsApp SOS"}</span>
                </h4>
              </div>
              <SosFamilyAlertAction
                scamType={result.category || "High-Risk Cyber Scam"}
                buttonTestId="high-risk-alert-family-btn"
                buttonLabel={t.sos?.whatsappAlertBtn || "Alert Family Now"}
                compact
              />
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

            <a
              href={whatsappUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-full border border-emerald-700 bg-emerald-600 px-5 py-2.5 text-xs sm:text-sm font-semibold uppercase tracking-wider text-white transition-all duration-300 hover:-translate-y-0.5 hover:bg-emerald-700 dark:border-emerald-400 dark:bg-emerald-500/20 dark:text-slate-100 dark:hover:bg-emerald-500/35 dark:hover:shadow-[0_0_24px_rgba(53,242,160,0.45)]"
            >
              <Share2 className="h-4 w-4" />
              <span>{t.result.shareBtn}</span>
            </a>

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
