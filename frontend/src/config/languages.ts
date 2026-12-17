// Language registry (documentation/LANGUAGE_SUPPORT.md).
// Only validated languages are selectable; everything else stays visible-but-disabled
// with an honest "planned" label so the UI never claims unsupported translations.

export interface LanguageOption {
  readonly code: string;
  readonly englishName: string;
  readonly translationStatus: "validated" | "in_progress" | "planned";
}

export const LANGUAGES: readonly LanguageOption[] = [
  { code: "en", englishName: "English", translationStatus: "validated" },
  { code: "hi", englishName: "Hindi", translationStatus: "planned" },
  { code: "bn", englishName: "Bengali", translationStatus: "planned" },
  { code: "mr", englishName: "Marathi", translationStatus: "planned" },
  { code: "te", englishName: "Telugu", translationStatus: "planned" },
  { code: "ta", englishName: "Tamil", translationStatus: "planned" },
  { code: "gu", englishName: "Gujarati", translationStatus: "planned" },
  { code: "ur", englishName: "Urdu", translationStatus: "planned" },
  { code: "kn", englishName: "Kannada", translationStatus: "planned" },
  { code: "or", englishName: "Odia", translationStatus: "planned" },
  { code: "ml", englishName: "Malayalam", translationStatus: "planned" },
  { code: "pa", englishName: "Punjabi", translationStatus: "planned" },
  { code: "as", englishName: "Assamese", translationStatus: "planned" },
  { code: "mai", englishName: "Maithili", translationStatus: "planned" },
  { code: "sa", englishName: "Sanskrit", translationStatus: "planned" },
  { code: "sat", englishName: "Santali", translationStatus: "planned" },
  { code: "sd", englishName: "Sindhi", translationStatus: "planned" },
  { code: "kok", englishName: "Konkani", translationStatus: "planned" },
  { code: "ne", englishName: "Nepali", translationStatus: "planned" },
  { code: "mni", englishName: "Manipuri (Meitei)", translationStatus: "planned" },
  { code: "brx", englishName: "Bodo", translationStatus: "planned" },
  { code: "doi", englishName: "Dogri", translationStatus: "planned" },
  { code: "ks", englishName: "Kashmiri", translationStatus: "planned" },
] as const;

export const SELECTABLE_LANGUAGES = LANGUAGES.filter(
  (language) => language.translationStatus === "validated",
);

export const PLANNED_LANGUAGE_COUNT = LANGUAGES.length - SELECTABLE_LANGUAGES.length;
