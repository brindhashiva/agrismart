import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { AuthForm } from "../components/auth/AuthForm";
import { Card } from "../components/common/Card";

export function RegisterPage() {
  const { t } = useTranslation();

  return (
    <div className="page page--narrow">
      <Card title={t("auth.registerTitle")} subtitle={t("auth.registerSubtitle")}>
        <AuthForm mode="register" />
        <p className="state-meta">
          {t("auth.hasAccount")} <Link to="/login">{t("auth.loginCta")}</Link>
        </p>
      </Card>
    </div>
  );
}
