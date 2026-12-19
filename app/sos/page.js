"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  ShieldAlert,
  PhoneCall,
  PhoneOff,
  WifiOff,
  FileWarning,
  CheckCircle2,
  RotateCcw,
  ExternalLink,
  AlertOctagon,
  Volume2,
  Square,
  UserCheck,
  Trash2,
  ArrowRight,
  UserX,
  Lock,
  FileText,
  Banknote,
  Flame,
} from "lucide-react";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import SosFamilyAlertAction from "@/components/SosFamilyAlertAction";
import GovReportModal from "@/components/GovReportModal";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import {
  clearTrustedFamily,
  formatDisplayPhone,
  getSavedTrustedFamily,
  saveTrustedFamily,
  speakWarningAudio,
  stopWarningAudio,
} from "@/lib/api";

export default function DigitalArrestSosPage() {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();
  const { isSpeaking: globalIsSpeaking, registerGuide, clearGuide } =
    useVoiceAssistant();

  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState([]);
  const [isSpeaking, setIsSpeaking] = useState(false);

  useEffect(() => {
    const sosText = `${t.sos.hangUpBanner}. ${t.sos.hangUpSub} ${t.sos.bannerText}`;
    registerGuide({
      id: "sos-guide",
      text: sosText,
      language: lang,
    });
    return () => {
      clearGuide("sos-guide");
    };
  }, [t.sos.hangUpBanner, t.sos.hangUpSub, t.sos.bannerText, lang, registerGuide, clearGuide]);

  useEffect(() => {
    if (!globalIsSpeaking && isSpeaking) {
      setIsSpeaking(false);
    }
  }, [globalIsSpeaking, isSpeaking]);

  // Trusted family contact persisted in localStorage
  const [familyNameInput, setFamilyNameInput] = useState("");
  const [savedFamilyName, setSavedFamilyName] = useState("");
  const [contactInput, setContactInput] = useState("");
  const [savedContactDigits, setSavedContactDigits] = useState("");
  const [contactFeedback, setContactFeedback] = useState({ type: "", text: "" });

  const questions = useMemo(
    () => [t.sos.q1, t.sos.q2, t.sos.q3, t.sos.q4],
    [t.sos.q1, t.sos.q2, t.sos.q3, t.sos.q4]
  );

  const stopSpeech = useCallback(() => {
    stopWarningAudio();
    setIsSpeaking(false);
  }, []);

  const speakHangUpAlert = useCallback(
    (languageCode = lang) => {
      const spoken = `${t.sos.hangUpBanner}. ${t.sos.hangUpSub}`;
      speakWarningAudio({
        text: spoken,
        language: languageCode,
        mode,
        onStart: () => setIsSpeaking(true),
        onEnd: () => setIsSpeaking(false),
      });
    },
    [lang, mode, t.sos.hangUpBanner, t.sos.hangUpSub]
  );

  // Load saved trusted contact from localStorage on mount
  useEffect(() => {
    const syncStored = () => {
      const saved = getSavedTrustedFamily();
      setSavedFamilyName(saved.name || "");
      setFamilyNameInput(saved.name || "");
      setSavedContactDigits(saved.phone || "");
      if (saved.phone) {
        setContactInput(
          saved.phone.startsWith("91") && saved.phone.length === 12
            ? saved.phone.slice(2)
            : saved.phone
        );
      }
    };
    syncStored();
    window.addEventListener("kavach:trusted-family-updated", syncStored);
    return () => {
      window.removeEventListener("kavach:trusted-family-updated", syncStored);
    };
  }, []);

  // Listen for Navbar SOS re-trigger while already on /sos
  useEffect(() => {
    const onSosTrigger = () => {
      stopSpeech();
      setAnswers([]);
      setStep(0);
    };
    window.addEventListener("kavach:sos-trigger", onSosTrigger);
    return () => {
      window.removeEventListener("kavach:sos-trigger", onSosTrigger);
    };
  }, [stopSpeech]);

  useEffect(() => {
    return () => {
      stopSpeech();
    };
  }, [stopSpeech]);

  const handleSaveContact = (e) => {
    e.preventDefault();
    const saved = saveTrustedFamily({
      name: familyNameInput,
      phone: contactInput,
    });
    if (!saved) {
      setContactFeedback({ type: "error", text: t.sos.contactInvalidMsg });
      return;
    }
    setSavedFamilyName(saved.name);
    setSavedContactDigits(saved.phone);
    setContactFeedback({ type: "success", text: t.sos.contactSavedMsg });
  };

  const handleClearContact = () => {
    clearTrustedFamily();
    setSavedFamilyName("");
    setFamilyNameInput("");
    setSavedContactDigits("");
    setContactInput("");
    setContactFeedback({ type: "", text: "" });
  };

  const handleAnswer = (isYes) => {
    const nextAnswers = [...answers, isYes];
    setAnswers(nextAnswers);
    const nextStep = step + 1;
    setStep(nextStep);

    if (nextStep >= questions.length) {
      const nextYesCount = nextAnswers.filter(Boolean).length;
      const nextDemandedMoney = nextAnswers[3] === true;
      if (nextYesCount >= 1 || nextDemandedMoney) {
        speakHangUpAlert(lang);
      }
    }
  };

  const resetWizard = () => {
    stopSpeech();
    setAnswers([]);
    setStep(0);
  };

  const yesCount = answers.filter(Boolean).length;
  const inUniformVideo = answers[0] === true;
  const toldNotToTell = answers[1] === true;
  const sentWarrant = answers[2] === true;
  const demandedMoney = answers[3] === true;
  const isComplete = step >= questions.length;
  const isScamAlertActive = isComplete && (yesCount >= 1 || demandedMoney);

  const verdict =
    yesCount >= 2 || demandedMoney
      ? {
          variant: "danger",
          title: t.sos.confirmedTitle,
          desc: t.sos.confirmedDesc,
          Icon: AlertOctagon,
          iconColor: "text-red-400",
        }
      : yesCount === 1
      ? {
          variant: "warning",
          title: t.sos.cautionTitle,
          desc: t.sos.cautionDesc,
          Icon: ShieldAlert,
          iconColor: "text-amber-300",
        }
      : {
          variant: "success",
          title: t.sos.safeTitle,
          desc: t.sos.safeDesc,
          Icon: CheckCircle2,
          iconColor: "text-[#35f2a0]",
        };

  const VerdictIcon = verdict.Icon;

  const timelineIcons = [UserX, Flame, Lock, FileText, Banknote];
  const timelineTriggered = [
    inUniformVideo,
    inUniformVideo || sentWarrant,
    toldNotToTell,
    sentWarrant,
    demandedMoney,
  ];
  const timelineStages = (t.sos.timelineStages || [
    "Fake Officer",
    "Fear",
    "Secrecy",
    "Fake Papers",
    "Demand for Money",
  ]).map((label, idx) => ({
    label,
    Icon: timelineIcons[idx % timelineIcons.length],
    active: timelineTriggered[idx],
  }));

  const checklistSteps = [
    {
      title: t.sos.step1Title,
      desc: t.sos.step1Desc,
      Icon: PhoneOff,
      bg: "bg-red-100 text-red-800 border border-red-300 dark:bg-red-500/20 dark:text-red-300 dark:border-red-400/45",
    },
    {
      title: t.sos.step2Title,
      desc: t.sos.step2Desc,
      Icon: WifiOff,
      bg: "bg-amber-100 text-amber-800 border border-amber-300 dark:bg-amber-500/20 dark:text-amber-300 dark:border-amber-400/45",
    },
    {
      title: t.sos.step3Title,
      desc: t.sos.step3Desc,
      Icon: FileWarning,
      bg: "bg-emerald-100 text-emerald-800 border border-emerald-300 dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-emerald-400/45",
    },
  ];

  return (
    <div className="mx-auto max-w-6xl px-4 pt-24 pb-14 sm:px-6 space-y-8 animate-kv-enter">
      {/* Large "Hang Up — This is a Scam" Emergency Alert Banner (appears on scam verdict) */}
      {isScamAlertActive && (
        <Card3D
          variant="danger"
          className="overflow-hidden border-2 border-red-400 bg-[linear-gradient(135deg,rgba(153,27,27,0.92),rgba(46,7,11,0.96))] shadow-[0_0_40px_rgba(239,68,68,0.45)] animate-kv-enter"
        >
          <div className="p-6 sm:p-8 space-y-5">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="space-y-2">
                <div className="inline-flex items-center gap-2 rounded-full border border-red-300/70 bg-red-600/40 px-3.5 py-1 text-xs font-bold uppercase tracking-[0.22em] text-red-50">
                  <AlertOctagon className="h-4 w-4 animate-pulse" />
                  <span>SOS EMERGENCY VERDICT</span>
                </div>
                <h2 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-white">
                  {t.sos.hangUpBanner}
                </h2>
                <p className="text-sm sm:text-base text-red-100 max-w-3xl leading-relaxed">
                  {t.sos.hangUpSub}
                </p>
              </div>

              <div className="flex flex-wrap gap-3 shrink-0">
                <Button3D
                  variant={isSpeaking ? "warning" : "primary"}
                  onClick={() =>
                    isSpeaking ? stopSpeech() : speakHangUpAlert(lang)
                  }
                >
                  {isSpeaking ? (
                    <>
                      <Square className="h-4 w-4 shrink-0 fill-current" />
                      <span>{t.sos.stopSpeakBtn}</span>
                    </>
                  ) : (
                    <>
                      <Volume2 className="h-4 w-4 shrink-0" />
                      <span>{t.sos.speakAlertBtn}</span>
                    </>
                  )}
                </Button3D>
              </div>
            </div>

            <div className="flex flex-wrap items-start gap-3 pt-2 border-t border-red-300/25">
              <SosFamilyAlertAction
                scamType="Digital Arrest Scam"
                autoTrigger={Boolean(savedContactDigits)}
                buttonTestId="sos-verdict-alert-family-btn"
                buttonLabel={t.sos.whatsappAlertBtn}
                buttonClassName="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-full bg-emerald-600 px-6 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-emerald-300/70 shadow-[0_0_24px_rgba(16,185,129,0.4)] hover:bg-emerald-500 disabled:opacity-60 transition-all duration-300"
              />

              <a
                href="tel:1930"
                className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-full bg-red-600 px-6 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-red-200/80 shadow-[0_0_24px_rgba(239,68,68,0.5)] hover:bg-red-500 transition-all duration-300"
              >
                <PhoneCall className="h-4 w-4 shrink-0 animate-pulse" />
                <span>{t.sos.call1930}</span>
              </a>
            </div>
          </div>
        </Card3D>
      )}

      {/* Reassuring High-Contrast SOS Header Banner */}
      <Card3D
        variant="danger"
        className="overflow-hidden border-red-500/50 bg-[linear-gradient(135deg,rgba(127,29,29,0.72),rgba(34,7,11,0.88))]"
      >
        <div className="p-6 sm:p-8 flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-3 max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-red-400/50 bg-[rgba(220,38,38,0.25)] px-3.5 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-red-100">
              <ShieldAlert className="h-4 w-4 text-red-300" />
              <span>{t.sos.bannerTitle}</span>
            </div>

            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-bold leading-tight text-[#fff1f2]">
              {t.sos.bannerText}
            </h1>

            <p className="text-sm sm:text-base text-red-100/90 leading-relaxed">
              {t.sos.bannerSub}
            </p>
          </div>

          <div className="shrink-0 flex flex-col gap-2.5 sm:flex-row sm:flex-wrap sm:items-center lg:flex-col lg:items-stretch">
            <a
              href="tel:1930"
              className="inline-flex min-h-[46px] w-full sm:w-auto lg:w-full items-center justify-center gap-2 rounded-full bg-red-600 px-6 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-red-300/70 shadow-[0_0_26px_rgba(239,68,68,0.55)] hover:-translate-y-0.5 hover:bg-red-500 transition-all duration-300"
            >
              <PhoneCall className="h-4 w-4 shrink-0 animate-pulse" />
              <span>{t.sos.call1930}</span>
            </a>

            <SosFamilyAlertAction
              scamType="Digital Arrest Scam"
              compact
              buttonTestId="sos-hero-alert-family-btn"
              buttonLabel={t.sos.whatsappAlertBtn}
              buttonClassName="inline-flex min-h-[46px] w-full sm:w-auto lg:w-full items-center justify-center gap-2 rounded-full bg-emerald-600/90 px-5 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-emerald-300/60 hover:bg-emerald-500 disabled:opacity-60 transition-all duration-300"
            />

            <GovReportModal
              buttonLabel="Report"
              variant="contrast"
              className="min-h-[46px] w-full sm:w-auto lg:w-full"
            />
          </div>
        </div>
      </Card3D>

      {/* Visual Scammer Script Timeline */}
      <Card3D className="p-6 sm:p-7 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-700">
          <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
            {t.sos.timelineTitle}
          </h2>
          <span className="text-xs font-medium text-slate-600 dark:text-slate-400">
            {timelineStages.map((s) => s.label).join(" → ")}
          </span>
        </div>

        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          {timelineStages.map((stage, idx) => {
            const StageIcon = stage.Icon;
            return (
              <React.Fragment key={idx}>
                <div
                  className={`flex-1 rounded-2xl border p-3.5 transition-all duration-300 ${
                    stage.active
                      ? "border-red-400 bg-red-50 shadow-sm dark:border-red-400/80 dark:bg-red-950/60 dark:shadow-[0_0_18px_rgba(239,68,68,0.28)]"
                      : "border-slate-200 bg-slate-50 dark:border-slate-700 dark:bg-slate-950/75"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <div
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border ${
                        stage.active
                          ? "border-red-300 bg-red-100 text-red-700 dark:border-red-400/60 dark:bg-red-500/25 dark:text-red-200"
                          : "border-emerald-300 bg-emerald-100 text-emerald-700 dark:border-emerald-400/35 dark:bg-emerald-500/15 dark:text-[#35f2a0]"
                      }`}
                    >
                      <StageIcon className="h-4 w-4" />
                    </div>
                    <div>
                      <p className="text-[10px] font-semibold uppercase tracking-widest text-slate-600 dark:text-slate-400">
                        Stage {idx + 1}
                      </p>
                      <p className="text-xs sm:text-sm font-bold text-slate-900 dark:text-slate-100">
                        {stage.label}
                      </p>
                    </div>
                  </div>
                </div>
                {idx < timelineStages.length - 1 && (
                  <ArrowRight className="hidden md:block h-4 w-4 shrink-0 text-emerald-600 dark:text-[#35f2a0]/70" />
                )}
              </React.Fragment>
            );
          })}
        </div>
      </Card3D>

      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Left: 4-Question Yes/No Emergency Checklist + Trusted Contact Setup */}
        <div className="lg:col-span-7 space-y-6">
          <Card3D className="p-6 sm:p-8 flex flex-col justify-between">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-4 dark:border-slate-700">
                <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                  {t.sos.wizardTitle}
                </h2>
                {!isComplete && (
                  <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-800 border border-emerald-300 dark:bg-emerald-500/15 dark:text-[#35f2a0] dark:border-emerald-400/40">
                    {t.sos.wizardStep} {step + 1} {t.sos.of} {questions.length}
                  </span>
                )}
              </div>

              {/* 4-Step Progress Bar */}
              <div className="mt-4 grid grid-cols-4 gap-2">
                {[0, 1, 2, 3].map((idx) => (
                  <div
                    key={idx}
                    className={`h-2 rounded-full transition-all duration-500 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                      idx < step || isComplete
                        ? "bg-emerald-600 dark:bg-[#35f2a0] dark:shadow-[0_0_10px_#35f2a0]"
                        : idx === step
                        ? "bg-emerald-400 dark:bg-[#35f2a0]/55"
                        : "bg-slate-200 dark:bg-slate-800"
                    }`}
                  />
                ))}
              </div>

              {!isComplete ? (
                <div key={`step-${step}`} className="mt-8 space-y-6 animate-kv-enter">
                  <div className="rounded-2xl border border-slate-200 bg-slate-50 p-6 dark:border-slate-700 dark:bg-slate-950/80">
                    <p className="text-lg sm:text-xl font-semibold text-slate-900 dark:text-slate-100 leading-snug">
                      {questions[step]}
                    </p>
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <Button3D
                      variant="danger"
                      size="lg"
                      onClick={() => handleAnswer(true)}
                      className="w-full"
                    >
                      <span>{t.sos.yes}</span>
                    </Button3D>
                    <Button3D
                      variant="secondary"
                      size="lg"
                      onClick={() => handleAnswer(false)}
                      className="w-full"
                    >
                      <span>{t.sos.no}</span>
                    </Button3D>
                  </div>
                </div>
              ) : (
                <div key="verdict" className="mt-6 space-y-5 animate-kv-enter">
                  <Card3D variant={verdict.variant} className="p-6">
                    <div className="flex items-start gap-4">
                      <div className="rounded-2xl bg-white p-3 border border-slate-200 dark:bg-slate-950/80 dark:border-slate-700 shrink-0">
                        <VerdictIcon className={`h-8 w-8 ${verdict.iconColor}`} />
                      </div>
                      <div className="space-y-2">
                        <h3 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                          {verdict.title}
                        </h3>
                        <p className="text-sm sm:text-base text-slate-800 dark:text-slate-200 leading-relaxed">
                          {verdict.desc}
                        </p>
                      </div>
                    </div>
                  </Card3D>

                  <div className="flex flex-wrap items-center gap-3">
                    <Button3D variant="secondary" onClick={resetWizard}>
                      <RotateCcw className="h-4 w-4 shrink-0" />
                      <span>{t.sos.resetWizard}</span>
                    </Button3D>

                    <SosFamilyAlertAction
                      scamType="Digital Arrest Scam"
                      compact
                      buttonTestId="sos-wizard-alert-family-btn"
                      buttonLabel={t.sos.whatsappAlertBtn}
                      buttonClassName="inline-flex min-h-[42px] items-center justify-center gap-2 rounded-full bg-emerald-600/90 px-5 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-emerald-300/70 hover:bg-emerald-500 disabled:opacity-60 transition-all duration-300"
                    />

                    <a
                      href="tel:1930"
                      className="inline-flex min-h-[42px] items-center justify-center gap-2 rounded-full bg-red-600 px-5 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-red-700 hover:bg-red-700 dark:bg-red-600/30 dark:text-red-100 dark:border-red-400/70 dark:hover:bg-red-600/45 transition-all duration-300"
                    >
                      <PhoneCall className="h-4 w-4 shrink-0" />
                      <span>{t.sos.call1930}</span>
                    </a>
                  </div>
                </div>
              )}
            </div>
          </Card3D>

          {/* Trusted Family Member Emergency Contact (localStorage) */}
          <Card3D className="p-6 sm:p-7 space-y-4">
            <div className="flex items-start justify-between gap-3 border-b border-slate-200 pb-3 dark:border-slate-700">
              <div>
                <h2 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <UserCheck className="h-5 w-5 text-emerald-600 dark:text-[#35f2a0]" />
                  <span>{t.sos.trustedTitle}</span>
                </h2>
                <p className="mt-1 text-xs sm:text-sm text-slate-600 dark:text-slate-300">
                  {t.sos.trustedDesc}
                </p>
              </div>
              {savedContactDigits && (
                <span className="shrink-0 rounded-full border border-emerald-300 bg-emerald-100 px-3 py-1 text-xs font-semibold text-emerald-900 dark:border-emerald-400/45 dark:bg-emerald-500/15 dark:text-[#35f2a0]">
                  {savedFamilyName ? `${savedFamilyName} · ` : ""}
                  {formatDisplayPhone(savedContactDigits)}
                </span>
              )}
            </div>

            <form onSubmit={handleSaveContact} className="space-y-3" data-testid="trusted-family-form">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                    {t.sos.trustedNameLabel || "Trusted Family Member Name"}
                  </label>
                  <input
                    type="text"
                    value={familyNameInput}
                    onChange={(e) => {
                      setFamilyNameInput(e.target.value);
                      if (contactFeedback.text) setContactFeedback({ type: "", text: "" });
                    }}
                    data-testid="trusted-family-name-input"
                    placeholder={t.sos.trustedNamePlaceholder || "e.g., Amma / Priya"}
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0]"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-300">
                    {t.sos.trustedLabel}
                  </label>
                  <input
                    type="tel"
                    value={contactInput}
                    onChange={(e) => {
                      setContactInput(e.target.value);
                      if (contactFeedback.text) setContactFeedback({ type: "", text: "" });
                    }}
                    data-testid="trusted-family-phone-input"
                    placeholder={t.sos.trustedPlaceholder}
                    className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:border-emerald-600 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950/85 dark:text-slate-100 dark:placeholder:text-slate-400 dark:focus:border-[#35f2a0]"
                  />
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Button3D type="submit" variant="primary" size="md" data-testid="save-trusted-family-btn">
                  <span>{t.sos.saveContactBtn}</span>
                </Button3D>
                {savedContactDigits && (
                  <Button3D
                    type="button"
                    variant="secondary"
                    size="md"
                    onClick={handleClearContact}
                  >
                    <Trash2 className="h-4 w-4 shrink-0" />
                    <span>{t.sos.clearContactBtn}</span>
                  </Button3D>
                )}
              </div>

              {contactFeedback.text && (
                <p
                  data-testid="trusted-family-feedback"
                  className={`text-xs font-medium ${
                    contactFeedback.type === "error"
                      ? "text-red-700 dark:text-red-300"
                      : "text-emerald-700 dark:text-[#35f2a0]"
                  }`}
                >
                  {contactFeedback.text}
                </p>
              )}
            </form>

            {!savedContactDigits && (
              <p className="text-xs text-slate-600 dark:text-slate-400">{t.sos.whatsappNeedNumber}</p>
            )}

            <SosFamilyAlertAction
              scamType="Digital Arrest Scam"
              buttonTestId="sos-card-alert-family-btn"
              buttonLabel={t.sos.whatsappAlertBtn}
              buttonClassName="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-full bg-emerald-50 px-5 py-2.5 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-emerald-900 border border-emerald-300 hover:bg-emerald-100 dark:bg-emerald-500/20 dark:text-[#35f2a0] dark:border-emerald-400/55 dark:hover:bg-emerald-500/35 disabled:opacity-60 transition-all duration-300"
            />
          </Card3D>
        </div>

        {/* Right: Emergency Action Checklist */}
        <div className="lg:col-span-5">
          <Card3D className="p-6 sm:p-8 h-full space-y-5">
            <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100 border-b border-slate-200 pb-4 dark:border-slate-700">
              {t.sos.checklistTitle}
            </h2>

            <div className="space-y-4">
              {checklistSteps.map((item, index) => {
                const Icon = item.Icon;
                return (
                  <div
                    key={index}
                    className="flex items-start gap-3.5 rounded-2xl border border-slate-200 bg-slate-50 p-4 transition-colors duration-300 hover:border-emerald-500/50 dark:border-slate-700 dark:bg-slate-950/75 dark:hover:border-emerald-400/50"
                  >
                    <div
                      className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${item.bg}`}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    <div>
                      <h3 className="text-sm sm:text-base font-semibold text-slate-900 dark:text-slate-100">
                        {item.title}
                      </h3>
                      <p className="mt-1 text-xs sm:text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                        {item.desc}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="pt-2 space-y-3">
              <SosFamilyAlertAction
                scamType="Digital Arrest Scam"
                compact
                buttonTestId="sos-checklist-alert-family-btn"
                buttonLabel={t.sos.whatsappAlertBtn}
                buttonClassName="flex min-h-[46px] w-full items-center justify-center gap-2 rounded-full bg-emerald-600 px-5 py-3 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-emerald-700 hover:bg-emerald-700 dark:bg-emerald-600/90 dark:border-emerald-300/60 dark:hover:bg-emerald-500 disabled:opacity-60 transition-all duration-300"
              />

              <a
                href="tel:1930"
                className="flex min-h-[46px] w-full items-center justify-center gap-2 rounded-full bg-red-600 px-5 py-3 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-white border border-red-700 hover:bg-red-700 dark:bg-red-600/30 dark:text-red-100 dark:border-red-400/70 dark:hover:bg-red-600/45 dark:hover:shadow-[0_0_24px_rgba(239,68,68,0.45)] transition-all duration-300"
              >
                <PhoneCall className="h-4 w-4 shrink-0" />
                <span>{t.sos.call1930}</span>
              </a>

              <a
                href="https://cybercrime.gov.in"
                target="_blank"
                rel="noopener noreferrer"
                className="flex min-h-[46px] w-full items-center justify-center gap-2 rounded-full bg-white px-5 py-3 text-center leading-tight text-xs sm:text-sm font-semibold uppercase tracking-wider text-slate-900 border border-slate-300 hover:border-emerald-600 dark:bg-slate-900 dark:text-slate-100 dark:border-slate-600 dark:hover:border-[#35f2a0] dark:hover:shadow-[0_0_20px_rgba(53,242,160,0.3)] transition-all duration-300"
              >
                <span>{t.sos.portalBtn}</span>
                <ExternalLink className="h-4 w-4 shrink-0 text-emerald-600 dark:text-[#35f2a0]" />
              </a>
            </div>
          </Card3D>
        </div>
      </div>
    </div>
  );
}
