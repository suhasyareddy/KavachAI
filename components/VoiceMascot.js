"use client";

import React, { useCallback, useEffect, useRef } from "react";
import GhostHaunt from "@/components/GhostHaunt";
import { useTheme } from "@/context/ThemeContext";
import { useLanguage } from "@/context/LanguageContext";
import { useVoiceAssistant } from "@/context/VoiceAssistantContext";
import { getVoiceState } from "@/lib/api";

const readLiveMouthOpen = () => getVoiceState().mouthOpen;

/**
 * Floating 60px circular cyan ghost avatar pill ("Veer — Voice Guide")
 * paired with white GhostHaunt (Veer mascot) summoned strictly during TTS playback
 * with real-time lip-syncing and zero 60fps React re-renders.
 */
export default function VoiceMascot() {
  const ghostRef = useRef(null);
  const { resolvedTheme } = useTheme();
  const { t } = useLanguage();
  const { isSpeaking, toggleVoiceGuide, stopSpeaking } = useVoiceAssistant();

  useEffect(() => {
    if (!ghostRef.current) return;
    if (isSpeaking) {
      ghostRef.current.summon();
    } else {
      ghostRef.current.dismiss();
    }
  }, [isSpeaking]);

  const handleGhostDismiss = useCallback(() => {
    if (getVoiceState().isSpeaking) {
      stopSpeaking();
    }
  }, [stopSpeaking]);

  const vg = t.voiceGuide || {};
  const labelText = vg.label || "Veer — Your Voice Helper";
  const statusText = isSpeaking
    ? vg.speakingStatus || "Veer speaking — tap to stop"
    : vg.idleStatus || "Tap to hear Veer";

  const isDark = resolvedTheme === "dark";

  return (
    <>
      <GhostHaunt
        ref={ghostRef}
        manualOnly
        speaking={isSpeaking}
        getMouthOpen={readLiveMouthOpen}
        size={0.26}
        position="bottom-right"
        particles={16000}
        accent="#ffffff"
        body="#ffffff"
        backdropGlow={isDark ? "#ffffff" : "#0f172a"}
        spriteShadow={isDark ? "rgba(255,255,255,0.45)" : "rgba(15,23,42,0.85)"}
        zIndex={55}
        onDismiss={handleGhostDismiss}
        className="sr-only"
      />

      <button
        type="button"
        onClick={toggleVoiceGuide}
        data-testid="voice-guide-pill"
        aria-pressed={isSpeaking}
        aria-label={`${labelText} — ${statusText}`}
        className={`pointer-events-auto group inline-flex items-center gap-2.5 rounded-full border p-1 pr-3.5 shadow-xl backdrop-blur-md transition-all duration-300 hover:-translate-y-0.5 focus:outline-none focus:ring-2 focus:ring-cyan-400 ${
          isSpeaking
            ? "border-cyan-500 bg-cyan-50/95 text-slate-900 shadow-[0_8px_28px_rgba(6,182,212,0.28)] dark:border-[#2ee6ee] dark:bg-slate-900/95 dark:text-slate-100 dark:shadow-[0_0_28px_rgba(46,230,238,0.45)]"
            : "border-cyan-400/75 bg-white/95 text-slate-900 hover:border-cyan-600 dark:border-cyan-400/50 dark:bg-slate-900/95 dark:text-slate-100 dark:hover:border-[#2ee6ee]"
        }`}
      >
        {/* 60px Circular Cyan Ghost Icon */}
        <span
          className={`relative flex h-[60px] w-[60px] shrink-0 items-center justify-center rounded-full border-2 transition-all duration-300 ${
            isSpeaking
              ? "border-cyan-600 bg-cyan-500/20 text-cyan-700 shadow-[0_0_20px_rgba(46,230,238,0.5)] dark:border-[#2ee6ee] dark:bg-[#2ee6ee]/20 dark:text-[#2ee6ee]"
              : "border-cyan-500/70 bg-cyan-50 text-cyan-700 group-hover:bg-cyan-100 dark:border-cyan-400/65 dark:bg-cyan-950/75 dark:text-[#2ee6ee] dark:group-hover:bg-cyan-900/60"
          }`}
        >
          {isSpeaking && (
            <span
              aria-hidden="true"
              className="absolute inset-0 rounded-full border border-cyan-400/60 animate-ping"
            />
          )}
          <svg
            width="30"
            height="30"
            viewBox="0 0 32 32"
            fill="none"
            aria-hidden="true"
            className="relative z-10"
          >
            <path
              d="M16 4C9.925 4 5 8.925 5 15V26.5C5 27.2 5.8 27.6 6.35 27.15L9.5 24.5L12.65 27.15C13.15 27.55 13.85 27.55 14.35 27.15L16 25.75L17.65 27.15C18.15 27.55 18.85 27.55 19.35 27.15L22.5 24.5L25.65 27.15C26.2 27.6 27 27.2 27 26.5V15C27 8.925 22.075 4 16 4Z"
              fill="#ffffff"
              fillOpacity={isDark ? "0.9" : "0.95"}
              stroke="currentColor"
              strokeWidth="2"
              strokeLinejoin="round"
            />
            <circle cx="12.2" cy="14" r="1.7" fill="#0f172a" />
            <circle cx="19.8" cy="14" r="1.7" fill="#0f172a" />
            <ellipse
              cx="16"
              cy="19.4"
              rx={isSpeaking ? 2.2 : 1.5}
              ry={isSpeaking ? 1.8 : 0.85}
              fill="#0f172a"
            />
          </svg>
        </span>

        {/* Label + Animated Equalizer Bars */}
        <span className="flex flex-col items-start text-left min-w-0">
          <span className="flex items-center gap-2">
            <span className="text-xs sm:text-sm font-bold tracking-tight text-slate-900 dark:text-slate-100 whitespace-nowrap">
              {labelText}
            </span>
            <span
              data-testid="voice-guide-equalizer"
              aria-hidden="true"
              className="inline-flex h-4 items-end gap-0.5 px-0.5"
            >
              <span
                className={`w-1 rounded-full bg-cyan-600 dark:bg-[#2ee6ee] kv-eq-bar ${
                  isSpeaking ? "h-4 active" : "h-1.5 opacity-60"
                }`}
              />
              <span
                className={`w-1 rounded-full bg-cyan-600 dark:bg-[#2ee6ee] kv-eq-bar ${
                  isSpeaking ? "h-4 active delay-1" : "h-2.5 opacity-75"
                }`}
              />
              <span
                className={`w-1 rounded-full bg-cyan-600 dark:bg-[#2ee6ee] kv-eq-bar ${
                  isSpeaking ? "h-4 active delay-2" : "h-2 opacity-70"
                }`}
              />
              <span
                className={`w-1 rounded-full bg-cyan-600 dark:bg-[#2ee6ee] kv-eq-bar ${
                  isSpeaking ? "h-4 active delay-3" : "h-1 opacity-55"
                }`}
              />
            </span>
          </span>
          <span className="max-w-[175px] truncate text-[11px] font-medium text-slate-600 dark:text-cyan-200/80">
            {statusText}
          </span>
        </span>
      </button>
    </>
  );
}
