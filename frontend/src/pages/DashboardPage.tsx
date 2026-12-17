import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { FEATURES } from "../config/features";
import { api, ApiError } from "../services/api";
import type { HealthLive, HealthReady } from "../types/api";
import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingState } from "../components/common/LoadingState";
import { StatusBadge } from "../components/common/StatusBadge";

type HealthState =
  | { phase: "loading" }
  | { phase: "error"; message: string; traceId?: string }
  | { phase: "ready"; live: HealthLive; readiness: HealthReady };

export function DashboardPage() {
  const { t } = useTranslation();
  const [state, setState] = useState<HealthState>({ phase: "loading" });

  const load = useCallback(async () => {
    setState({ phase: "loading" });
    try {
      const [live, readiness] = await Promise.all([
        api.liveHealth(),
        api.readyHealth(),
      ]);
      setState({ phase: "ready", live, readiness });
    } catch (error) {
      const apiError = error as ApiError;
      setState({
        phase: "error",
        message: apiError.message,
        traceId: apiError.traceId,
      });
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const database =
    state.phase === "ready"
      ? state.readiness.components.find(
          (component) => component.component === "database",
        )
      : undefined;
  const databaseOk = database?.status === "ok";

  return (
    <div className="page">
      <div className="page__heading">
        <h2>{t("dashboard.heading")}</h2>
        <p>{t("dashboard.subheading")}</p>
      </div>

      {state.phase === "loading" && (
        <LoadingState label={t("states.loading")} />
      )}

      {state.phase === "error" && (
        <ErrorState
          title={t("states.errorTitle")}
          message={state.message}
          traceId={state.traceId}
          retryLabel={t("states.retry")}
          onRetry={() => void load()}
        />
      )}

      {state.phase === "ready" && (
        <>
          <div className="status-grid">
            <Card
              title={t("dashboard.apiStatusTitle")}
              subtitle={t("dashboard.apiStatusDetail")}
              actions={
                <StatusBadge tone="ok" label={t("status.ok")} />
              }
            >
              <p className="metric-value">{state.live.service}</p>
              <p className="state-meta">
                {t("dashboard.versionLabel", {
                  version: state.live.version,
                })}
              </p>
              <p className="state-meta">
                {t("dashboard.environmentLabel", {
                  environment: state.live.environment,
                })}
              </p>
            </Card>

            <Card
              title={t("dashboard.databaseStatusTitle")}
              subtitle={t("dashboard.databaseStatusDetail")}
              actions={
                <StatusBadge
                  tone={databaseOk ? "ok" : "unavailable"}
                  label={
                    databaseOk ? t("status.ok") : t("status.unavailable")
                  }
                />
              }
            >
              <p className="metric-value">
                {databaseOk ? "PostgreSQL" : (database?.detail ?? "PostgreSQL")}
              </p>
            </Card>
          </div>

          <Card
            title={t("dashboard.emptyFarmsTitle")}
            className="card--flat"
          >
            <EmptyState
              title={t("dashboard.emptyFarmsTitle")}
              description={t("dashboard.emptyFarmsDescription")}
            />
          </Card>
        </>
      )}

      <div className="page__heading page__heading--secondary">
        <h3>{t("dashboard.modulesHeading")}</h3>
        <p>{t("dashboard.modulesSubheading")}</p>
      </div>

      <ul className="module-grid">
        {FEATURES.map((feature) => (
          <li key={feature.id} className="module-card">
            <Link to={feature.route} className="module-card__link">
              <span className="module-card__title">
                {t(`feature.${feature.id}.title`)}
              </span>
              <span className="module-card__description">
                {t(`feature.${feature.id}.description`)}
              </span>
              <StatusBadge tone="planned" label={t("status.planned")} />
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
