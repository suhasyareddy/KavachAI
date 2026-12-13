"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { LANGUAGES, SUPPORTED_LANGUAGES } from "@/lib/translations";

const LanguageContext = createContext(null);

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState("en");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("kavach_lang");
      if (saved && LANGUAGES[saved]) {
        setLangState(saved);
      }
    } catch {
      // Ignore storage access restrictions
    }
  }, []);

  const setLang = (code) => {
    if (!LANGUAGES[code]) return;
    setLangState(code);
    try {
      window.localStorage.setItem("kavach_lang", code);
    } catch {
      // Ignore storage access restrictions
    }
  };

  const value = {
    lang,
    setLang,
    t: LANGUAGES[lang] || LANGUAGES.en,
    languages: SUPPORTED_LANGUAGES,
  };

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    throw new Error("useLanguage must be used inside LanguageProvider");
  }
  return ctx;
}
