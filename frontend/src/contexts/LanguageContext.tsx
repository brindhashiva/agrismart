// Language selection context. Only validated languages can be selected; the picker
// lists planned languages as disabled options so the UI communicates real capability.

import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useTranslation } from "react-i18next";

import {
  LANGUAGES,
  PLANNED_LANGUAGE_COUNT,
  SELECTABLE_LANGUAGES,
} from "../config/languages";

interface LanguageContextValue {
  readonly currentCode: string;
  readonly selectable: typeof SELECTABLE_LANGUAGES;
  readonly planned: typeof LANGUAGES;
  readonly plannedCount: number;
  readonly select: (code: string) => void;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: ReactNode }) {
  const { i18n } = useTranslation();
  const [currentCode, setCurrentCode] = useState<string>(i18n.language ?? "en");

  const select = useCallback(
    (code: string) => {
      const language = SELECTABLE_LANGUAGES.find(
        (option) => option.code === code,
      );
      if (!language) {
        return; // Refuse to switch to a language without validated translations.
      }
      void i18n.changeLanguage(code);
      document.documentElement.lang = code;
      setCurrentCode(code);
    },
    [i18n],
  );

  const value = useMemo<LanguageContextValue>(
    () => ({
      currentCode,
      selectable: SELECTABLE_LANGUAGES,
      planned: LANGUAGES,
      plannedCount: PLANNED_LANGUAGE_COUNT,
      select,
    }),
    [currentCode, select],
  );

  return (
    <LanguageContext.Provider value={value}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage(): LanguageContextValue {
  const context = useContext(LanguageContext);
  if (!context) {
    throw new Error("useLanguage must be used within LanguageProvider");
  }
  return context;
}
