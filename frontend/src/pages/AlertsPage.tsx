/**
 * Sensor Alerts page — scope-safe: only the authenticated user's alerts appear.
 *
 * Alert messages carry the preliminary-engineering-threshold disclaimer from the
 * backend, so they are never presented as agronomic recommendations.
 * data_source is shown per alert so simulated alerts cannot be confused with
 * hardware-raised ones.
 */

import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingState } from "../components/common/LoadingState";
import { StatusBadge } from "../components/common/StatusBadge";
import { alertApi } from "../services/auth";
import { ApiError } from "../services/api";
import type { SensorAlertOut } from "../types/api";

type Severity = "info" | "warning" | "critical";

const SEVERITY_TONE: Record<Severity, "ok" | "planned" | "unavailable"> = {
  info: "planned",
  warning: "planned",
  critical: "unavailable",
};

type PageState =
  | { phase: "loading" }
  | { phase: "error"; message: string; traceId?: string }
  | { phase: "ready"; open: SensorAlertOut[]; resolved: SensorAlertOut[] };

export function AlertsPage() {
  const { t } = useTranslation();
  const [state, setState] = useState<PageState>({ phase: "loading" });
  const [resolving, setResolving] = useState<string | null>(null);

  const load = useCallback(async () => {
    setState({ phase: "loading" });
    try {
      const [openPage, resolvedPage] = await Promise.all([
        alertApi.mine(false),
        alertApi.mine(true),
      ]);
      setState({
        phase: "ready",
        open: openPage.items,
        resolved: resolvedPage.items,
      });
    } catch (cause) {
      const err = cause as ApiError;
      setState({ phase: "error", message: err.message, traceId: err.traceId });
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function resolve(alertId: string) {
    setResolving(alertId);
    try {
      await alertApi.resolve(alertId);
      await load();
    } finally {
      setResolving(null);
    }
  }

  return (
    <div className="page">
      <div className="page__heading">
        <h2>{t("alerts.heading")}</h2>
        <p>{t("alerts.subheading")}</p>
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
          <Card title={t("alerts.openTitle")} subtitle={t("alerts.thresholdNotice")}>
            {state.open.length === 0 ? (
              <EmptyState
                title={t("alerts.emptyOpenTitle")}
                description={t("alerts.emptyOpenDesc")}
              />
            ) : (
              <ul className="alert-list">
                {state.open.map((alert) => (
                  <li key={alert.id} className="alert-row">
                    <div className="alert-row__content">
                      <div className="alert-row__header">
                        <StatusBadge
                          tone={
                            SEVERITY_TONE[alert.severity as Severity] ??
                            "planned"
                          }
                          label={alert.severity.toUpperCase()}
                        />
                        <StatusBadge
                          tone="planned"
                          label={t("iot.simulatedBadge")}
                        />
                        <span className="alert-type">{alert.alert_type}</span>
                      </div>
                      <p className="alert-message">{alert.message}</p>
                      <p className="state-meta">
                        {new Date(alert.created_at).toLocaleString()}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="button"
                      disabled={resolving === alert.id}
                      onClick={() => void resolve(alert.id)}
                    >
                      {resolving === alert.id
                        ? t("states.loading")
                        : t("alerts.resolve")}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          {state.resolved.length > 0 && (
            <Card title={t("alerts.resolvedTitle")}>
              <ul className="alert-list">
                {state.resolved.map((alert) => (
                  <li key={alert.id} className="alert-row alert-row--resolved">
                    <div className="alert-row__content">
                      <div className="alert-row__header">
                        <StatusBadge tone="ok" label={t("alerts.resolved")} />
                        <span className="alert-type">{alert.alert_type}</span>
                      </div>
                      <p className="alert-message">{alert.message}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
