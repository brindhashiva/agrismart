// i18next bootstrap. English ships validated; every other registered language stays
// planned until it passes the per-language checks in LANGUAGE_SUPPORT.md. Adding a
// language means adding src/i18n/locales/<code>.json and flipping its status in
// src/config/languages.ts — no structural change.

import i18next from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";

export const SUPPORTED_I18N_CODES = ["en"] as const;
export type I18nCode = (typeof SUPPORTED_I18N_CODES)[number];

void i18next.use(initReactI18next).init({
  resources: {
    en: { translation: en },
  },
  lng: "en",
  fallbackLng: "en",
  interpolation: { escapeValue: false },
  returnEmptyString: false,
});

export default i18next;
