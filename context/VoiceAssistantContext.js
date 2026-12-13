"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import {
  getVoiceState,
  speakWarningAudio,
  stopWarningAudio,
  subscribeVoiceState,
} from "@/lib/api";

const VoiceAssistantContext = createContext(null);

export function VoiceAssistantProvider({ children }) {
  const pathname = usePathname();
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();

  // Only re-render consumers when isSpeaking boolean flips — NEVER at 60fps for mouthOpen!
  const [isSpeaking, setIsSpeaking] = useState(() =>
    Boolean(getVoiceState().isSpeaking)
  );
  const activeGuideRef = useRef(null);

  useEffect(() => {
    return subscribeVoiceState((next, speakingChanged) => {
      if (speakingChanged) {
        setIsSpeaking(Boolean(next.isSpeaking));
      }
    });
  }, []);

  const registerGuide = useCallback((guide) => {
    activeGuideRef.current = guide || null;
  }, []);

  const clearGuide = useCallback((guideId) => {
    if (!guideId || activeGuideRef.current?.id === guideId) {
      activeGuideRef.current = null;
    }
  }, []);

  const getFallbackSpeechForRoute = useCallback(() => {
    if (pathname?.startsWith("/sos")) {
      return `${t.sos.hangUpBanner}. ${t.sos.hangUpSub}`;
    }
    if (pathname?.startsWith("/about")) {
      return t.voiceGuide?.defaultAboutSpeech || t.about?.subtitle || "";
    }
    if (pathname?.startsWith("/learn")) {
      return t.voiceGuide?.defaultLearnSpeech || t.learn?.subtitle || "";
    }
    if (pathname?.startsWith("/dashboard")) {
      return t.voiceGuide?.defaultDashboardSpeech || t.dashboard?.subtitle || "";
    }
    return t.voiceGuide?.defaultHomeSpeech || t.hero?.subtitle || "";
  }, [pathname, t]);

  const toggleVoiceGuide = useCallback(() => {
    if (getVoiceState().isSpeaking) {
      stopWarningAudio();
      return;
    }

    const registered = activeGuideRef.current;
    const textToSpeak = (registered?.text || getFallbackSpeechForRoute() || "").trim();
    if (!textToSpeak) return;

    speakWarningAudio({
      text: textToSpeak,
      language: lang || registered?.language || "en",
      mode,
    });
  }, [getFallbackSpeechForRoute, lang, mode]);

  const value = useMemo(
    () => ({
      isSpeaking,
      registerGuide,
      clearGuide,
      toggleVoiceGuide,
      stopSpeaking: stopWarningAudio,
    }),
    [isSpeaking, registerGuide, clearGuide, toggleVoiceGuide]
  );

  return (
    <VoiceAssistantContext.Provider value={value}>
      {children}
    </VoiceAssistantContext.Provider>
  );
}

export function useVoiceAssistant() {
  const ctx = useContext(VoiceAssistantContext);
  if (!ctx) {
    throw new Error(
      "useVoiceAssistant must be used inside VoiceAssistantProvider"
    );
  }
  return ctx;
}
