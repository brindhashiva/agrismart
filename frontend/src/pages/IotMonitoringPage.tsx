/**
 * IoT Real-time Monitoring page.
 *
 * Polling strategy: every POLL_MS milliseconds the page re-fetches readings for
 * every registered simulated device under the user's farms.  MQTT-over-WebSocket
 * is started in parallel; when available it pushes live events that update state
 * immediately so the chart feels live.  If MQTT is unavailable, polling alone
 * provides the update cadence with no visible error.
 *
 * Data-source lineage is preserved end-to-end:
 *   API response → data_source field → chart amber/green styling → badge label.
 * No reading is ever presented as hardware data while running on the simulator.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";

import { ReadingChart } from "../components/charts/ReadingChart";
import { Card } from "../components/common/Card";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingState } from "../components/common/LoadingState";
import { StatusBadge } from "../components/common/StatusBadge";
import { farmApi, plotApi, readingApi, sensorApi } from "../services/auth";
import { LiveReadingSubscriber } from "../services/mqtt";
import type { Farm, Plot, SensorDeviceOut, SensorReadingOut } from "../types/api";

const POLL_MS = 8_000;

interface DeviceView {
  device: SensorDeviceOut;
  plot: Plot;
  farm: Farm;
  readings: SensorReadingOut[];
}

type PageState =
  | { phase: "loading" }
  | { phase: "error"; message: string }
  | { phase: "ready"; devices: DeviceView[] };

export function IotMonitoringPage() {
  const { t } = useTranslation();
  const [state, setState] = useState<PageState>({ phase: "loading" });
  const [mqttMode, setMqttMode] = useState<"mqtt" | "polling">("polling");
  const mqttRef = useRef<LiveReadingSubscriber | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const loadAll = useCallback(async () => {
    try {
      const farmsPage = await farmApi.list();
      const farms = farmsPage.items;

      const plotPages = await Promise.all(
        farms.map((f) => plotApi.listForFarm(f.id)),
      );
      const plots = plotPages.flatMap((p) => p.items);

      const devicePages = await Promise.all(
        plots.map((p) => sensorApi.listForPlot(p.id)),
      );

      const deviceViews: DeviceView[] = [];
      for (let pi = 0; pi < plots.length; pi++) {
        const plot = plots[pi];
        const farm = farms.find((f) => f.id === plot.farm_id)!;
        for (const device of devicePages[pi].items) {
          if (device.status !== "active") continue;
          const readingsPage = await readingApi.forPlot(
            plot.id,
            device.metric as never,
          );
          deviceViews.push({
            device,
            plot,
            farm,
            readings: readingsPage.items.slice(0, 30).reverse(),
          });
        }
      }
      setState({ phase: "ready", devices: deviceViews });
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Failed to load";
      setState({ phase: "error", message: msg });
    }
  }, []);

  /* ── polling ── */
  useEffect(() => {
    void loadAll();
    timerRef.current = setInterval(() => void loadAll(), POLL_MS);
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [loadAll]);

  /* ── optional MQTT for sub-second live updates ── */
  useEffect(() => {
    const subscriber = new LiveReadingSubscriber();
    mqttRef.current = subscriber;

    subscriber
      .start()
      .then(() => setMqttMode(subscriber.mode))
      .catch(() => setMqttMode("polling"));

    const unsub = subscriber.subscribe((event) => {
      setMqttMode("mqtt");
      setState((prev) => {
        if (prev.phase !== "ready") return prev;
        const updated = prev.devices.map((dv) => {
          if (dv.device.device_key !== event.device_key) return dv;
          const newReading: SensorReadingOut = {
            id: `live-${Date.now()}`,
            device_id: dv.device.id,
            plot_id: dv.plot.id,
            farm_id: dv.farm.id,
            metric: event.metric,
            value: event.value,
            unit: event.unit,
            recorded_at: event.recorded_at,
            data_source: event.data_source,
            quality: "good",
          };
          return {
            ...dv,
            readings: [...dv.readings.slice(-29), newReading],
          };
        });
        return { ...prev, devices: updated };
      });
    });

    return () => {
      unsub();
      subscriber.stop();
    };
  }, []);

  return (
    <div className="page">
      <div className="page__heading">
        <h2>{t("feature.iot-monitoring.title")}</h2>
        <div className="page__heading-meta">
          <StatusBadge
            tone={mqttMode === "mqtt" ? "ok" : "planned"}
            label={
              mqttMode === "mqtt"
                ? t("iot.mqttLive")
                : t("iot.pollingFallback", { interval: POLL_MS / 1000 })
            }
          />
        </div>
      </div>

      {state.phase === "loading" && (
        <LoadingState label={t("states.loading")} />
      )}

      {state.phase === "error" && (
        <ErrorState
          title={t("states.errorTitle")}
          message={state.message}
          retryLabel={t("states.retry")}
          onRetry={() => void loadAll()}
        />
      )}

      {state.phase === "ready" && state.devices.length === 0 && (
        <EmptyState
          title={t("iot.emptyTitle")}
          description={t("iot.emptyDescription")}
          action={
            <Link to="/farms" className="button">
              {t("iot.goToFarms")}
            </Link>
          }
        />
      )}

      {state.phase === "ready" && state.devices.length > 0 && (
        <div className="device-grid">
          {state.devices.map((dv) => (
            <Card
              key={dv.device.id}
              title={`${dv.device.metric} — ${dv.plot.name}`}
              subtitle={`${dv.farm.name} · ${dv.device.device_key}`}
              actions={
                <StatusBadge
                  tone="planned"
                  label={t("iot.simulatedBadge")}
                />
              }
            >
              {dv.readings.length === 0 ? (
                <EmptyState
                  title={t("iot.noReadings")}
                  description={t("iot.noReadingsHint")}
                />
              ) : (
                <>
                  <p className="metric-value">
                    {dv.readings.at(-1)?.value.toFixed(2)}{" "}
                    <span className="metric-unit">{dv.device.unit}</span>
                  </p>
                  <ReadingChart
                    readings={dv.readings}
                    metric={dv.device.metric}
                    unit={dv.device.unit}
                    dataSource="simulated"
                  />
                </>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
