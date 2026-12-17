import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { Card } from "../components/common/Card";

export function NotFoundPage() {
  const { t } = useTranslation();

  return (
    <div className="page">
      <Card title={t("notFound.title")}>
        <p>{t("notFound.description")}</p>
        <Link className="button button--text" to="/">
          {t("nav.dashboard")}
        </Link>
      </Card>
    </div>
  );
}
