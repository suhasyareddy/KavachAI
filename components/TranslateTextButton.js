"use client";

import React, { useEffect, useState } from "react";
import { Languages, Loader2, RotateCcw } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { useAppMode } from "@/context/AppModeContext";
import { translateTextWithBackend } from "@/lib/api";

/**
 * Compact "Translate Text" action button powered by POST /api/translate (Groq AI)
 * for dynamic scan explanations, pasted messages, and community ticker posts.
 */
export default function TranslateTextButton({
  text,
  compact = false,
  testId = "translate-text-btn",
}) {
  const { lang, t } = useLanguage();
  const { mode } = useAppMode();

  const [isTranslating, setIsTranslating] = useState(false);
  const [translatedText, setTranslatedText] = useState("");
  const [translatedLang, setTranslatedLang] = useState("");
  const [showOriginal, setShowOriginal] = useState(false);

  useEffect(() => {
    setTranslatedText("");
    setTranslatedLang("");
    setShowOriginal(false);
  }, [text, lang]);

  const cleaned = String(text || "").trim();
  if (!cleaned) return null;

  const tr = t.translate || {};
  const hasTranslation = Boolean(translatedText && translatedLang === lang);

  const handleClick = async () => {
    if (isTranslating) return;
    if (hasTranslation) {
      setShowOriginal((prev) => !prev);
      return;
    }

    setIsTranslating(true);
    try {
      const res = await translateTextWithBackend({
        text: cleaned,
        targetLanguage: lang,
        mode,
      });
      setTranslatedText(res.translatedText || cleaned);
      setTranslatedLang(lang);
      setShowOriginal(false);
    } finally {
      setIsTranslating(false);
    }
  };

  return (
    <div className={compact ? "space-y-2" : "space-y-2.5"}>
      <button
        type="button"
        onClick={handleClick}
        disabled={isTranslating}
        data-testid={testId}
        className="inline-flex items-center gap-1.5 rounded-full border border-teal-300 bg-teal-50 px-3 py-1 text-[11px] font-semibold text-teal-900 hover:bg-teal-100 disabled:opacity-60 dark:border-teal-400/50 dark:bg-teal-500/15 dark:text-teal-200 dark:hover:bg-teal-500/25 transition-colors"
      >
        {isTranslating ? (
          <Loader2 className="h-3 w-3 animate-spin" />
        ) : hasTranslation && !showOriginal ? (
          <RotateCcw className="h-3 w-3" />
        ) : (
          <Languages className="h-3 w-3" />
        )}
        <span>
          {isTranslating
            ? tr.translatingLabel || "Translating..."
            : hasTranslation && !showOriginal
            ? tr.showOriginalLabel || "Show Original"
            : tr.btnLabel || "Translate Text"}
        </span>
      </button>

      {hasTranslation && !showOriginal && (
        <div
          data-testid="translated-text-box"
          className="rounded-xl border border-teal-300/80 bg-teal-50/75 px-3.5 py-2.5 text-xs sm:text-sm leading-relaxed text-slate-900 dark:border-teal-400/40 dark:bg-teal-950/50 dark:text-slate-100"
        >
          <span className="mb-1 inline-block rounded-full bg-teal-200/80 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-teal-950 dark:bg-teal-500/25 dark:text-teal-200">
            {tr.translatedBadge || "Translated"} ({lang.toUpperCase()})
          </span>
          <p className="whitespace-pre-wrap">{translatedText}</p>
        </div>
      )}
    </div>
  );
}
