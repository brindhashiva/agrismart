import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingState } from "../components/common/LoadingState";
import { farmApi } from "../services/auth";
import { ApiError } from "../services/api";
import type { Farm } from "../types/api";

type LoadState =
  | { phase: "loading" }
  | { phase: "error"; message: string; traceId?: string }
  | { phase: "ready"; farms: Farm[]; total: number };

export function FarmsPage() {
  const { t } = useTranslation();
  const [state, setState] = useState<LoadState>({ phase: "loading" });
  const [name, setName] = useState("");
  const [area, setArea] = useState("");
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setState({ phase: "loading" });
    try {
      const page = await farmApi.list();
      setState({ phase: "ready", farms: page.items, total: page.total });
    } catch (cause) {
      const error = cause as ApiError;
      setState({
        phase: "error",
        message: error.message,
        traceId: error.traceId,
      });
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function createFarm(event: FormEvent) {
    event.preventDefault();
    if (!name.trim() || creating) {
      return;
    }
    setCreating(true);
    setFormError(null);
    try {
      await farmApi.create(name.trim(), area ? Number(area) : undefined);
      setName("");
      setArea("");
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
        <h2>{t("farms.heading")}</h2>
        <p>{t("farms.subheading")}</p>
      </div>

      <Card title={t("farms.createTitle")}>
        <form className="inline-form" onSubmit={createFarm}>
          <label className="field">
            <span>{t("farms.name")}</span>
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
          <label className="field">
            <span>{t("farms.area")}</span>
            <input
              inputMode="decimal"
              value={area}
              onChange={(event) => setArea(event.target.value)}
              placeholder="12.5"
            />
          </label>
          <button type="submit" className="button" disabled={!name.trim() || creating}>
            {creating ? t("states.loading") : t("farms.create")}
          </button>
        </form>
        {formError && (
          <p className="form-error" role="alert">
            {formError}
          </p>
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
      {state.phase === "ready" && state.farms.length === 0 && (
        <EmptyState
          title={t("farms.emptyTitle")}
          description={t("farms.emptyDescription")}
        />
      )}
      {state.phase === "ready" && state.farms.length > 0 && (
        <ul className="entity-list">
          {state.farms.map((farm) => (
            <li key={farm.id} className="entity-row">
              <Link to={`/farms/${farm.id}`} className="entity-row__main">
                <strong>{farm.name}</strong>
                <span className="state-meta">
                  {t("farms.areaLabel", { area: farm.area_hectares ?? "—" })}
                </span>
              </Link>
              <button
                type="button"
                className="button button--danger"
                onClick={async () => {
                  if (window.confirm(t("farms.deleteConfirm", { name: farm.name }))) {
                    await farmApi.delete(farm.id);
                    await load();
                  }
                }}
              >
                {t("farms.delete")}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
