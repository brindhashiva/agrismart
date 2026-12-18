import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";

import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingState } from "../components/common/LoadingState";
import { StatusBadge } from "../components/common/StatusBadge";
import { plotApi, sensorApi } from "../services/auth";
import { ApiError } from "../services/api";
import type { Plot, SensorDeviceOut, SensorReadingOut } from "../types/api";

type State =
  | { phase: "loading" }
  | { phase: "error"; message: string; traceId?: string }
  | {
      phase: "ready";
      plots: Plot[];
      devices: SensorDeviceOut[];
      readings: SensorReadingOut[];
    };

export function FarmDetailPage() {
  const { farmId = "" } = useParams();
  const { t } = useTranslation();
  const [state, setState] = useState<State>({ phase: "loading" });
  const [plotName, setPlotName] = useState("");
  const [plotArea, setPlotArea] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    setState({ phase: "loading" });
    try {
      const plots = await plotApi.listForFarm(farmId);
      const devices = await Promise.all(
        plots.items.map((plot) => sensorApi.listForPlot(plot.id)),
      );
      setState({
        phase: "ready",
        plots: plots.items,
        devices: devices.flatMap((page) => page.items),
        readings: [],
      });
    } catch (cause) {
      const error = cause as ApiError;
      setState({ phase: "error", message: error.message, traceId: error.traceId });
    }
  }, [farmId]);

  useEffect(() => {
    void load();
  }, [load]);

  async function createPlot(event: FormEvent) {
    event.preventDefault();
    if (!plotName.trim() || creating) {
      return;
    }
    setCreating(true);
    setFormError(null);
    try {
      await plotApi.create(farmId, plotName.trim(), plotArea ? Number(plotArea) : undefined);
      setPlotName("");
      setPlotArea("");
      await load();
    } catch (cause) {
      setFormError((cause as ApiError).message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="page">
      <div className="page__heading">
        <h2>{t("plots.heading")}</h2>
        <p>
          <Link to="/farms">{t("farms.backToList")}</Link>
        </p>
      </div>

      <Card title={t("plots.createTitle")}>
        <form className="inline-form" onSubmit={createPlot}>
          <label className="field">
            <span>{t("plots.name")}</span>
            <input
              value={plotName}
              onChange={(event) => setPlotName(event.target.value)}
            />
          </label>
          <label className="field">
            <span>{t("plots.area")}</span>
            <input
              inputMode="decimal"
              value={plotArea}
              onChange={(event) => setPlotArea(event.target.value)}
              placeholder="3.2"
            />
          </label>
          <button type="submit" className="button" disabled={!plotName.trim() || creating}>
            {creating ? t("states.loading") : t("plots.create")}
          </button>
        </form>
        {formError && (
          <p className="form-error" role="alert">{formError}</p>
        )}
      </Card>

      {state.phase === "loading" && <LoadingState label={t("states.loading")} />}
      {state.phase === "error" && (
        <ErrorState
          title={t("states.errorTitle")}
          message={state.message}
          traceId={state.traceId}
          retryLabel={t("states.retry")}
          onRetry={() => void load()}
        />
      )}
      {state.phase === "ready" && state.plots.length === 0 && (
        <EmptyState
          title={t("plots.emptyTitle")}
          description={t("plots.emptyDescription")}
        />
      )}
      {state.phase === "ready" && (
        <ul className="entity-list">
          {state.plots.map((plot) => (
            <li key={plot.id} className="entity-row">
              <Link to={`/plots/${plot.id}`} className="entity-row__main">
                <strong>{plot.name}</strong>
                <span className="state-meta">
                  {t("plots.soilPh", { ph: plot.soil_ph ?? "—" })}
                </span>
              </Link>
              <button
                type="button"
                className="button button--danger"
                onClick={async () => {
                  if (window.confirm(t("plots.deleteConfirm", { name: plot.name }))) {
                    await plotApi.delete(plot.id);
                    await load();
                  }
                }}
              >
                {t("plots.delete")}
              </button>
            </li>
          ))}
        </ul>
      )}

      {state.phase === "ready" && (
        <Card
          title={t("farms.devicesTitle")}
          subtitle={t("farms.simulatedNotice")}
          actions={<StatusBadge tone="planned" label={t("status.planned")} />}
        >
          {state.devices.length === 0 ? (
            <EmptyState
              title={t("devices.emptyTitle")}
              description={t("devices.emptyDescription")}
            />
          ) : (
            <ul className="entity-list">
              {state.devices.map((device) => (
                <li key={device.id} className="entity-row entity-row--compact">
                  <span className="entity-row__main">
                    <strong>{device.metric}</strong>
                    <span className="state-meta">{device.device_key}</span>
                  </span>
                  <StatusBadge
                    tone="planned"
                    label={`${device.data_source} · ${device.status}`}
                  />
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
    </div>
  );
}
