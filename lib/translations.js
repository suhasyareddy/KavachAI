import { SUPPORTED_LANGUAGES, LANGUAGES as BASE_LANGUAGES } from "@/data/languages";
import { SITE_TRANSLATIONS } from "@/lib/siteTranslations";

function mergeLanguagePack(code) {
  const base = BASE_LANGUAGES[code] || BASE_LANGUAGES.en;
  const extra = SITE_TRANSLATIONS[code] || SITE_TRANSLATIONS.en;

  return {
    ...base,
    nav: {
      ...base.nav,
      about: extra.navAbout,
    },
    voiceGuide: {
      ...base.voiceGuide,
      defaultAboutSpeech: extra.voiceGuideAbout,
    },
    translate: extra.translate,
    resultExtra: extra.resultExtra,
    dashboardExtra: extra.dashboardExtra,
    learnExtra: extra.learnExtra,
    scrollHero: extra.scrollHero,
    about: extra.about,
    scanner: {
      ...base.scanner,
      tabs: {
        ...base.scanner.tabs,
        ...(extra.scannerTabs || {}),
      },
      emergencyInputs: extra.emergencyInputs || {},
      ...(extra.darkwebScannerExtra || {}),
    },
    darkwebResult: {
      ...base.darkwebResult,
      ...(extra.darkwebResultExtra || {}),
    },
    govtActions: extra.govtActions || {},
  };
}

export const LANGUAGES = {
  en: mergeLanguagePack("en"),
  kn: mergeLanguagePack("kn"),
  hi: mergeLanguagePack("hi"),
  te: mergeLanguagePack("te"),
};

export { SUPPORTED_LANGUAGES };
