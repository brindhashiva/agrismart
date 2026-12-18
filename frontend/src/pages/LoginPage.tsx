import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { AuthForm } from "../components/auth/AuthForm";
import { Card } from "../components/common/Card";
import { useAuth } from "../contexts/AuthContext";

export function LoginPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const navigate = useNavigate();

  if (user) {
    navigate("/", { replace: true });
  }

  return (
    <div className="page page--narrow">
      <Card title={t("auth.loginTitle")} subtitle={t("auth.loginSubtitle")}>
        <AuthForm mode="login" />
        <p className="state-meta">
          {t("auth.noAccount")}{" "}
          <Link to="/register">{t("auth.registerCta")}</Link>
        </p>
      </Card>
    </div>
  );
}
