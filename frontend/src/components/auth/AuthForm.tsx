import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";

import { useAuth } from "../../contexts/AuthContext";
import { ApiError } from "../../services/api";

export interface AuthFormProps {
  mode: "login" | "register";
}

export function AuthForm({ mode }: AuthFormProps) {
  const { t } = useTranslation();
  const { login, register } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const valid =
    mode === "login"
      ? email.trim().length > 3 && password.length > 0
      : email.trim().length > 3 &&
        password.length >= 8 &&
        /[a-zA-Z]/.test(password) &&
        /\d/.test(password);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!valid || busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") {
        await login(email.trim(), password);
      } else {
        await register(email.trim(), password, fullName.trim() || undefined);
      }
    } catch (cause) {
      const apiError = cause as ApiError;
      setError(apiError.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="auth-form" onSubmit={submit} noValidate>
      {mode === "register" && (
        <label className="field">
          <span>{t("auth.fullName")}</span>
          <input
            value={fullName}
            onChange={(event) => setFullName(event.target.value)}
            autoComplete="name"
          />
        </label>
      )}
      <label className="field">
        <span>{t("auth.email")}</span>
        <input
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="email"
        />
      </label>
      <label className="field">
        <span>{t("auth.password")}</span>
        <input
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
          autoComplete={mode === "login" ? "current-password" : "new-password"}
        />
        {mode === "register" && (
          <small className="field-hint">{t("auth.passwordHint")}</small>
        )}
      </label>
      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" className="button" disabled={!valid || busy}>
        {busy ? t("states.loading") : t(`auth.submit.${mode}`)}
      </button>
    </form>
  );
}
