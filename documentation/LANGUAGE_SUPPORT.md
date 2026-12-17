# AgriSmart — Multilingual Support Plan

Target: all 22 Eighth Schedule languages of the Indian Constitution plus English, 23
languages in total, with per-language validation for UI translation, speech (STT/TTS) and
RAG retrieval quality. Languages are enabled per capability only after validation passes;
the platform never claims a language it has not verified.

## Language matrix

| # | Language | ISO code | Translation | Speech (STT/TTS) | RAG retrieval |
| --- | --- | --- | --- | --- | --- |
| 1 | English | `en` | in progress (all shipped UI keys translated; team review pending) | planned | planned |
| 2 | Hindi | `hi` | planned | planned | planned |
| 3 | Bengali | `bn` | planned | planned | planned |
| 4 | Marathi | `mr` | planned | planned | planned |
| 5 | Telugu | `te` | planned | planned | planned |
| 6 | Tamil | `ta` | planned | planned | planned |
| 7 | Gujarati | `gu` | planned | planned | planned |
| 8 | Urdu | `ur` | planned | planned | planned |
| 9 | Kannada | `kn` | planned | planned | planned |
| 10 | Odia | `or` | planned | planned | planned |
| 11 | Malayalam | `ml` | planned | planned | planned |
| 12 | Punjabi | `pa` | planned | planned | planned |
| 13 | Assamese | `as` | planned | planned | planned |
| 14 | Maithili | `mai` | planned | planned | planned |
| 15 | Sanskrit | `sa` | planned | planned | planned |
| 16 | Santali | `sat` | planned | planned | planned |
| 17 | Sindhi | `sd` | planned | planned | planned |
| 18 | Konkani | `kok` | planned | planned | planned |
| 19 | Nepali | `ne` | planned | planned | planned |
| 20 | Manipuri (Meitei) | `mni` | planned | planned | planned |
| 21 | Bodo | `brx` | planned | planned | planned |
| 22 | Dogri | `doi` | planned | planned | planned |
| 23 | Kashmiri | `ks` | planned | planned | planned |

Status values: `planned` → `in_progress` → `validated` (or `blocked` with a documented
reason, e.g., no adequate STT model for a language yet). This table is mirrored in the
`language_capabilities` database table and served by `GET /languages`; the frontend
language switcher shows only languages validated for the capability being used.

## Architecture

- **UI translation**: one JSON resource file per language under
  `frontend/src/i18n/locales/<code>.json` with a shared key namespace. Keys are added in
  English first; a locale file with missing keys falls back to English with a visible
  development-mode indicator rather than silently rendering raw keys.
- **Assistant / RAG**: multilingual sentence embeddings retrieve from a FAISS index whose
  chunks carry language metadata (`rag_documents.language`). Retrieved context plus the
  user's language go to the LLM with an instruction to answer in that language.
- **Speech**: STT/TTS providers are configured per language in the backend settings;
  languages without a validated speech model expose text-only assistant interaction.
- **Adding languages**: add a locale file, register the row in `language_capabilities`,
  run the validation checklist, and flip statuses. The system is open-ended by design, so
  additional languages beyond the 23 are a data/config change, not a code change.

## Per-language validation checklist

A language may be marked `validated` for a capability only when:

- **Translation**: every UI namespace translated and reviewed by a team member or
  consultant literate in the language; no missing-key fallbacks in the reviewed namespaces.
- **RAG retrieval**: a fixed evaluation set of questions in that language (stored under
  `ai/rag/eval/<code>/`) reaches the retrieval quality threshold agreed during Phase 8;
  thresholds recorded in this file once defined, from real evaluation runs only.
- **Speech (voice assistant)**: STT word accuracy and TTS intelligibility verified on a
  recorded sample set for that language; results logged with the sample count.
- **Rendering**: font/glyph checks for the script (including Ol Chiki for Santali and
  Meitei Mayek for Manipuri) pass on target browsers.

Any metric reported in this file or the README must come from an executed evaluation run;
until then statuses remain `planned`/`in_progress`.
