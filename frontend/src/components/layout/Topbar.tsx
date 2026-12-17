import { useTranslation } from "react-i18next";

import { useLanguage } from "../../contexts/LanguageContext";
import { StatusBadge } from "../common/StatusBadge";

export interface TopbarProps {
  onMenuToggle: () => void;
}

export function Topbar({ onMenuToggle }: TopbarProps) {
  const { t } = useTranslation();
  const { currentCode, selectable, select } = useLanguage();

  return (
    <header className="topbar">
      <button
        type="button"
        className="menu-button"
        aria-label={t("nav.dashboard")}
        onClick={onMenuToggle}
      >
        <span aria-hidden="true">≡</span>
      </button>

      <div className="topbar__title">
        <h1>{t("app.name")}</h1>
        <span className="topbar__tagline">{t("app.tagline")}</span>
      </div>

      <div className="topbar__controls">
        <label className="language-picker">
          <span className="visually-hidden">{t("language.label")}</span>
          <select
            value={currentCode}
            onChange={(event) => select(event.target.value)}
          >
            {selectable.map((language) => (
              <option key={language.code} value={language.code}>
                {language.englishName}
              </option>
            ))}
          </select>
        </label>
        <StatusBadge tone="planned" label={t("status.planned")} />
      </div>
    </header>
  );
}
