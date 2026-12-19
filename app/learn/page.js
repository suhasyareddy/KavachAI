"use client";

import React, { useEffect, useState } from "react";
import {
  Award,
  CheckCircle2,
  XCircle,
  ChevronDown,
  Volume2,
  Square,
  ExternalLink,
  RotateCcw,
  ArrowRight,
  MessageSquareWarning,
  ShieldCheck,
} from "lucide-react";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import { speakWarningAudio, stopWarningAudio } from "@/lib/api";
import {
  QUIZ_SCENARIOS,
  OFFICIAL_PORTALS,
  getLocalizedScamGuides,
} from "@/data/mockData";

export default function CyberAwarenessHubPage() {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();
  const { isSpeaking: globalIsSpeaking } = useVoiceAssistant();

  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedChoice, setSelectedChoice] = useState(null);
  const [score, setScore] = useState(0);
  const [quizCompleted, setQuizCompleted] = useState(false);

  const guides = getLocalizedScamGuides(lang).filter(
    (g) => g.id !== "digital-arrest"
  );
  const [expandedGuideId, setExpandedGuideId] = useState(guides[0]?.id || null);
  const [speakingGuideId, setSpeakingGuideId] = useState(null);

  useEffect(() => {
    if (!globalIsSpeaking && speakingGuideId) {
      setSpeakingGuideId(null);
    }
  }, [globalIsSpeaking, speakingGuideId]);

  useEffect(() => {
    stopWarningAudio();
    setSpeakingGuideId(null);
    return () => {
      stopWarningAudio();
    };
  }, [lang]);

  const lx = t.learnExtra || {};
  const rawQuizScenarios = lx.quizScenarios?.length ? lx.quizScenarios : QUIZ_SCENARIOS;
  const quizScenarios = rawQuizScenarios.filter(
    (q) => !/digital\s*arrest|ಡಿಜಿಟಲ್\s*ಅರೆಸ್ಟ್|डिजिटल\s*अरेस्ट|డిజిటల్\s*అరెస్ట్/i.test(`${q.message || ""} ${q.explanation || ""}`)
  );
  const officialPortals = lx.officialPortals?.length ? lx.officialPortals : OFFICIAL_PORTALS;
  const currentScenario = quizScenarios[currentIdx] || quizScenarios[0];

  const handleChoice = (choice) => {
    if (selectedChoice !== null) return;
    setSelectedChoice(choice);
    if (choice === currentScenario.answer) {
      setScore((prev) => prev + 1);
    }
  };

  const handleNextScenario = () => {
    if (currentIdx < quizScenarios.length - 1) {
      setCurrentIdx((prev) => prev + 1);
      setSelectedChoice(null);
    } else {
      setQuizCompleted(true);
    }
  };

  const handleRestartQuiz = () => {
    setCurrentIdx(0);
    setSelectedChoice(null);
    setScore(0);
    setQuizCompleted(false);
  };

  const handleToggleGuideSpeech = (guide) => {
    if (speakingGuideId === guide.id) {
      stopWarningAudio();
      setSpeakingGuideId(null);
      return;
    }

    const textToRead = `${guide.title}. ${guide.bullets.join(" ")}`;
    speakWarningAudio({
      text: textToRead,
      language: lang || "en",
      mode,
      onStart: () => setSpeakingGuideId(guide.id),
      onEnd: () => setSpeakingGuideId(null),
    });
  };

  const scoreTier =
    score >= 4
      ? {
          label: "Cyber Rakshak Gold",
          color:
            "text-[#35f2a0] bg-[rgba(53,242,160,0.16)] border-[rgba(53,242,160,0.45)]",
        }
      : score >= 2
      ? {
          label: "Alert Citizen Silver",
          color:
            "text-amber-300 bg-[rgba(245,158,11,0.18)] border-amber-400/50",
        }
      : {
          label: "Keep Practicing!",
          color: "text-red-300 bg-[rgba(220,38,38,0.2)] border-red-400/50",
        };

  return (
    <div className="mx-auto max-w-7xl px-4 pt-24 pb-14 sm:px-6 space-y-10 animate-kv-enter">
      {/* Page Header */}
      <div className="space-y-2 max-w-3xl">
        <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
          {t.learn.title}
        </h1>
        <p className="text-sm sm:text-base text-slate-700 dark:text-slate-300 leading-relaxed">
          {t.learn.subtitle}
        </p>
      </div>

      {/* Section 1: "Spot the Scam" Mini-Game */}
      <section>
        <Card3D variant="indigo" className="p-6 sm:p-8 space-y-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between border-b border-slate-200 pb-4 dark:border-slate-700">
            <div>
              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-slate-100">
                {t.learn.quizTitle}
              </h2>
              <p className="text-sm text-slate-600 dark:text-slate-300">{t.learn.quizSubtitle}</p>
            </div>
            <div className="inline-flex items-center gap-2 rounded-full border border-emerald-300 bg-emerald-100 px-4 py-1.5 text-sm font-semibold text-emerald-900 dark:border-emerald-400/45 dark:bg-slate-950/75 dark:text-[#35f2a0] self-start sm:self-auto">
              <Award className="h-4 w-4 text-emerald-700 dark:text-[#a6f04a]" />
              <span>
                {lx.scoreWord || "Score"}: {score} / {quizScenarios.length}
              </span>
            </div>
          </div>

          {!quizCompleted ? (
            <div
              key={`quiz-${currentIdx}`}
              className="space-y-6 animate-kv-enter"
            >
              <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-[0.2em] text-slate-600 dark:text-slate-400">
                <span>
                  {lx.scenarioWord || "Scenario"} {currentIdx + 1} {lx.ofWord || "of"} {quizScenarios.length}
                </span>
                <span>{currentScenario.channel}</span>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6 space-y-3 shadow-sm dark:border-slate-700 dark:bg-slate-950/80">
                <div className="flex items-center gap-2 text-xs font-semibold text-slate-600 dark:text-slate-400">
                  <MessageSquareWarning className="h-4 w-4 text-emerald-600 dark:text-[#35f2a0]" />
                  <span>{lx.fromWord || "From"}: {currentScenario.sender}</span>
                </div>
                <p className="text-base sm:text-lg font-medium text-slate-900 dark:text-slate-100 leading-relaxed">
                  &ldquo;{currentScenario.message}&rdquo;
                </p>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <Button3D
                  variant="success"
                  size="lg"
                  disabled={selectedChoice !== null}
                  onClick={() => handleChoice("SAFE")}
                  className="w-full"
                >
                  <span>{t.learn.safeBtn}</span>
                </Button3D>
                <Button3D
                  variant="danger"
                  size="lg"
                  disabled={selectedChoice !== null}
                  onClick={() => handleChoice("SCAM")}
                  className="w-full"
                >
                  <span>{t.learn.scamBtn}</span>
                </Button3D>
              </div>

              {selectedChoice !== null && (
                <div
                  className={`rounded-2xl border p-5 space-y-4 animate-kv-enter ${
                    selectedChoice === currentScenario.answer
                      ? "border-emerald-300 bg-emerald-50 dark:border-emerald-400/50 dark:bg-emerald-950/60"
                      : "border-red-300 bg-red-50 dark:border-red-400/50 dark:bg-red-950/60"
                  }`}
                >
                  <div className="flex items-start gap-3">
                    {selectedChoice === currentScenario.answer ? (
                      <CheckCircle2 className="h-6 w-6 text-emerald-600 dark:text-[#35f2a0] shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="h-6 w-6 text-red-600 dark:text-red-400 shrink-0 mt-0.5" />
                    )}
                    <div>
                      <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
                        {selectedChoice === currentScenario.answer
                          ? t.learn.correct
                          : t.learn.incorrect}
                      </h3>
                      <p className="mt-1 text-sm sm:text-base text-slate-800 dark:text-slate-200 leading-relaxed">
                        {currentScenario.explanation}
                      </p>
                    </div>
                  </div>

                  <div className="flex justify-end">
                    <Button3D variant="primary" onClick={handleNextScenario}>
                      <span>{t.learn.nextQuestion}</span>
                      <ArrowRight className="h-4 w-4" />
                    </Button3D>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-emerald-300 bg-white p-8 text-center space-y-4 animate-kv-enter dark:border-emerald-400/35 dark:bg-slate-950/80">
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700 border border-emerald-300 dark:bg-emerald-500/15 dark:text-[#35f2a0] dark:border-emerald-400/45">
                <ShieldCheck className="h-9 w-9" />
              </div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-600 dark:text-slate-400">
                {t.learn.scoreBadge}
              </p>
              <p className="text-4xl font-bold text-slate-900 dark:text-slate-100">
                {score} / {quizScenarios.length}
              </p>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-4 py-1.5 text-sm font-semibold ${scoreTier.color}`}
              >
                <Award className="h-4 w-4" />
                <span>{scoreTier.label}</span>
              </span>
              <Button3D variant="primary" onClick={handleRestartQuiz}>
                <RotateCcw className="h-4 w-4" />
                <span>{t.learn.restartQuiz}</span>
              </Button3D>
            </div>
          )}
        </Card3D>
      </section>

      {/* Section 2: Bite-Sized Smooth Expandable Scam Guides */}
      <section className="space-y-5">
        <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
          {t.learn.guidesTitle}
        </h2>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3 items-start">
          {guides.map((guide) => {
            const isExpanded = expandedGuideId === guide.id;
            const isSpeaking = speakingGuideId === guide.id;
            const cardVariant =
              guide.color === "red"
                ? "danger"
                : guide.color === "amber"
                ? "warning"
                : "indigo";

            return (
              <Card3D
                key={guide.id}
                variant={cardVariant}
                className="p-5 flex flex-col justify-between space-y-4"
              >
                <div>
                  <button
                    type="button"
                    onClick={() =>
                      setExpandedGuideId(isExpanded ? null : guide.id)
                    }
                    className="flex w-full items-start justify-between gap-2 text-left"
                  >
                    <div>
                      <span className="inline-block rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-slate-800 border border-slate-300 dark:bg-slate-950/80 dark:text-slate-200 dark:border-slate-700 mb-2">
                        {guide.badge}
                      </span>
                      <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">
                        {guide.title}
                      </h3>
                    </div>
                    <span className="mt-1 rounded-full bg-white p-1.5 border border-slate-300 text-emerald-700 dark:bg-slate-950/80 dark:border-slate-700 dark:text-[#35f2a0]">
                      <ChevronDown
                        className={`h-4 w-4 transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                          isExpanded ? "rotate-180" : ""
                        }`}
                      />
                    </span>
                  </button>

                  {/* Smooth CSS grid-row collapse */}
                  <div className={`kv-smooth-collapse ${isExpanded ? "open" : ""}`}>
                    <div>
                      <ul className="mt-3 space-y-2.5 rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-800 dark:border-slate-700 dark:bg-slate-950/80 dark:text-slate-200">
                        {guide.bullets.map((bullet, bIdx) => (
                          <li key={bIdx} className="flex items-start gap-2">
                            <span className="mt-2 h-1.5 w-1.5 rounded-full bg-emerald-600 dark:bg-[#35f2a0] shrink-0" />
                            <span className="leading-relaxed">{bullet}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>

                <div className="pt-1">
                  <Button3D
                    variant={isSpeaking ? "warning" : "secondary"}
                    size="sm"
                    onClick={() => handleToggleGuideSpeech(guide)}
                    className="w-full"
                  >
                    {isSpeaking ? (
                      <>
                        <Square className="h-4 w-4 fill-current" />
                        <span>{t.learn.stopReading}</span>
                      </>
                    ) : (
                      <>
                        <Volume2 className="h-4 w-4 text-emerald-600 dark:text-[#35f2a0]" />
                        <span>{t.learn.readAloud}</span>
                      </>
                    )}
                  </Button3D>
                </div>
              </Card3D>
            );
          })}
        </div>
      </section>

      {/* Section 3: Official Government Reporting Links */}
      <section className="space-y-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            {t.learn.officialTitle}
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-300">{t.learn.officialSub}</p>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {officialPortals.map((portal, idx) => {
            const isExternal = portal.url.startsWith("http");
            return (
              <Card3D
                key={idx}
                interactive
                className="p-5 flex flex-col justify-between space-y-4"
              >
                <div className="space-y-2">
                  <span className="inline-block rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-900 border border-emerald-300 dark:bg-emerald-500/15 dark:text-[#35f2a0] dark:border-emerald-400/40">
                    {portal.badge}
                  </span>
                  <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
                    {portal.name}
                  </h3>
                  <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">
                    {portal.description}
                  </p>
                </div>

                <a
                  href={portal.url}
                  target={isExternal ? "_blank" : undefined}
                  rel={isExternal ? "noopener noreferrer" : undefined}
                  className="inline-flex items-center justify-center gap-2 rounded-full bg-emerald-600 px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-white border border-emerald-700 hover:bg-emerald-700 dark:bg-emerald-500/20 dark:text-slate-100 dark:border-emerald-400 dark:hover:bg-emerald-500/35 dark:hover:shadow-[0_0_20px_rgba(53,242,160,0.4)] transition-all duration-300"
                >
                  <span>
                    {isExternal
                      ? lx.openPortalBtn || "Open Official Portal"
                      : lx.call1930Btn || "Call 1930 Now"}
                  </span>
                  {isExternal && <ExternalLink className="h-4 w-4" />}
                </a>
              </Card3D>
            );
          })}
        </div>
      </section>
    </div>
  );
}
