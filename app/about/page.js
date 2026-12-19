"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldCheck,
  Sparkles,
  Layers,
  ScanSearch,
  Cpu,
  Volume2,
  Square,
  ShieldAlert,
  Smartphone,
  BookmarkPlus,
  ImagePlus,
  HeartHandshake,
  ArrowRight,
  History,
} from "lucide-react";
import Card3D from "@/components/ui/Card3D";
import Button3D from "@/components/ui/Button3D";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import { speakWarningAudio, stopWarningAudio } from "@/lib/api";

export default function AboutAndGuidePage() {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();
  const { isSpeaking: globalIsSpeaking, registerGuide, clearGuide } =
    useVoiceAssistant();
  const [isSpeaking, setIsSpeaking] = useState(false);

  const ab = t.about || {};
  const layers = Array.isArray(ab.layers) ? ab.layers : [];
  const easySteps = Array.isArray(ab.easySteps) ? ab.easySteps : [];

  const fullSpeechText = [
    ab.title,
    ab.storyTitle,
    ab.storyBody,
    ab.whatTitle,
    ab.whatBody,
    ...easySteps.map((s) => `${s.step}: ${s.title}. ${s.desc}`),
  ]
    .filter(Boolean)
    .join(" ");

  useEffect(() => {
    if (!fullSpeechText) return undefined;
    registerGuide({
      id: "about-guide",
      text: fullSpeechText,
      language: lang,
    });
    return () => {
      clearGuide("about-guide");
    };
  }, [fullSpeechText, lang, registerGuide, clearGuide]);

  useEffect(() => {
    if (!globalIsSpeaking && isSpeaking) {
      setIsSpeaking(false);
    }
  }, [globalIsSpeaking, isSpeaking]);

  useEffect(() => {
    stopWarningAudio();
    setIsSpeaking(false);
    return () => {
      stopWarningAudio();
    };
  }, [lang]);

  const handleToggleSpeech = () => {
    if (isSpeaking) {
      stopWarningAudio();
      setIsSpeaking(false);
      return;
    }
    speakWarningAudio({
      text: fullSpeechText,
      language: lang || "en",
      mode,
      onStart: () => setIsSpeaking(true),
      onEnd: () => setIsSpeaking(false),
    });
  };

  const layerIcons = [ScanSearch, Cpu, Volume2, ShieldAlert];
  const easyIcons = [Smartphone, BookmarkPlus, ImagePlus, HeartHandshake];

  return (
    <div className="mx-auto max-w-6xl px-4 pt-24 pb-16 sm:px-6 space-y-10 animate-kv-enter">
      {/* Header */}
      <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
        <div className="space-y-3 max-w-3xl">
          <span className="inline-flex items-center gap-2 rounded-full border border-emerald-300 bg-emerald-50 px-3.5 py-1 text-xs font-semibold uppercase tracking-[0.18em] text-emerald-800 dark:border-emerald-400/45 dark:bg-emerald-500/15 dark:text-[#35f2a0]">
            <ShieldCheck className="h-4 w-4" />
            <span>{ab.badge}</span>
          </span>
          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight text-slate-900 dark:text-slate-100 leading-tight">
            {ab.title}
          </h1>
          <p className="text-base sm:text-lg text-slate-700 dark:text-slate-300 leading-relaxed">
            {ab.subtitle}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <Button3D
            variant={isSpeaking ? "warning" : "primary"}
            onClick={handleToggleSpeech}
            data-testid="about-listen-btn"
          >
            {isSpeaking ? (
              <>
                <Square className="h-4 w-4 fill-current" />
                <span>{ab.stopListenBtn}</span>
              </>
            ) : (
              <>
                <Volume2 className="h-4 w-4" />
                <span>{ab.listenBtn}</span>
              </>
            )}
          </Button3D>
        </div>
      </div>

      {/* Section 1: Story & What This App Is All About */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card3D variant="indigo" className="p-6 sm:p-8 space-y-3">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-teal-300 bg-teal-50 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-teal-800 dark:border-teal-400/45 dark:bg-teal-500/15 dark:text-[#5df0d0]">
            <History className="h-3.5 w-3.5" />
            <span>{ab.storyBadge}</span>
          </span>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            {ab.storyTitle}
          </h2>
          <p className="text-base sm:text-lg leading-relaxed text-slate-800 dark:text-slate-200">
            {ab.storyBody}
          </p>
        </Card3D>

        <Card3D variant="success" className="p-6 sm:p-8 space-y-3">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-emerald-800 dark:border-emerald-400/45 dark:bg-emerald-500/15 dark:text-[#35f2a0]">
            <Sparkles className="h-3.5 w-3.5" />
            <span>{ab.whatBadge}</span>
          </span>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100">
            {ab.whatTitle}
          </h2>
          <p className="text-base sm:text-lg leading-relaxed text-slate-800 dark:text-slate-200">
            {ab.whatBody}
          </p>
        </Card3D>
      </div>

      {/* Section 2: How It Works (4-Layer Protection) */}
      <section className="space-y-5">
        <div className="space-y-1">
          <h2 className="flex items-center gap-2 text-2xl sm:text-3xl font-bold text-slate-900 dark:text-slate-100">
            <Layers className="h-6 w-6 text-emerald-600 dark:text-[#35f2a0]" />
            <span>{ab.layersTitle}</span>
          </h2>
          <p className="text-sm sm:text-base text-slate-700 dark:text-slate-300">
            {ab.layersSubtitle}
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
          {layers.map((layer, idx) => {
            const Icon = layerIcons[idx % layerIcons.length];
            return (
              <Card3D key={layer.num || idx} interactive className="p-6 space-y-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-emerald-300 bg-emerald-100 text-emerald-700 dark:border-emerald-400/45 dark:bg-emerald-500/20 dark:text-[#35f2a0]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <span className="text-xs font-bold uppercase tracking-widest text-emerald-700 dark:text-[#35f2a0]">
                      LAYER {layer.num}
                    </span>
                    <h3 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100">
                      {layer.title}
                    </h3>
                  </div>
                </div>
                <p className="text-sm sm:text-base leading-relaxed text-slate-700 dark:text-slate-200">
                  {layer.desc}
                </p>
              </Card3D>
            );
          })}
        </div>
      </section>

      {/* Section 3: Easy Access Guide (For Elders & Low-Tech Users) */}
      <section data-testid="easy-access-guide" className="space-y-5">
        <Card3D className="p-6 sm:p-8 space-y-6 border-2 border-emerald-300/80 dark:border-emerald-400/45">
          <div className="space-y-2 border-b border-slate-200 pb-4 dark:border-slate-700">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-bold uppercase tracking-wider text-amber-900 dark:border-amber-400/45 dark:bg-amber-500/20 dark:text-amber-200">
              <span>{ab.easyBadge}</span>
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-slate-100">
              {ab.easyTitle}
            </h2>
            <p className="text-base sm:text-lg text-slate-700 dark:text-slate-300">
              {ab.easySubtitle}
            </p>
          </div>

          <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
            {easySteps.map((item, idx) => {
              const Icon = easyIcons[idx % easyIcons.length];
              return (
                <div
                  key={idx}
                  className="rounded-2xl border border-slate-200 bg-slate-50 p-5 sm:p-6 space-y-3 shadow-sm dark:border-slate-700 dark:bg-slate-950/80"
                >
                  <div className="flex items-center gap-3.5">
                    <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-emerald-600 text-lg font-extrabold text-white shadow-sm dark:bg-[#35f2a0] dark:text-slate-950">
                      {idx + 1}
                    </span>
                    <div className="min-w-0">
                      <p className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-[#35f2a0]">
                        {item.step}
                      </p>
                      <h3 className="text-lg sm:text-xl font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                        <Icon className="h-5 w-5 shrink-0 text-emerald-600 dark:text-[#35f2a0]" />
                        <span>{item.title}</span>
                      </h3>
                    </div>
                  </div>
                  <p className="text-base sm:text-lg leading-relaxed text-slate-800 dark:text-slate-200">
                    {item.desc}
                  </p>
                </div>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              href="/#scanner-workspace"
              className="inline-flex items-center gap-2 rounded-full bg-emerald-600 px-6 py-3 text-sm font-semibold uppercase tracking-wider text-white border border-emerald-700 hover:bg-emerald-700 dark:bg-[#35f2a0] dark:text-slate-950 dark:border-emerald-400 dark:hover:bg-emerald-300 transition-all"
            >
              <span>{ab.ctaScanner}</span>
              <ArrowRight className="h-4 w-4" />
            </Link>

            <Link
              href="/sos"
              className="inline-flex items-center gap-2 rounded-full bg-red-600 px-6 py-3 text-sm font-semibold uppercase tracking-wider text-white border border-red-700 hover:bg-red-700 dark:bg-red-600/30 dark:text-red-100 dark:border-red-400/70 dark:hover:bg-red-600/45 transition-all"
            >
              <ShieldAlert className="h-4 w-4" />
              <span>{ab.ctaSos}</span>
            </Link>
          </div>
        </Card3D>
      </section>
    </div>
  );
}
