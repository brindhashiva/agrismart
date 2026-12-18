// Authentication API calls plus the authenticated farm/plot/sensor/alert clients.

import { request, requestAuth } from "./api";
import type {
  Farm,
  Page,
  Plot,
  SensorAlertOut,
  SensorDeviceOut,
  SensorMetric,
  SensorReadingOut,
  TokenPair,
  User,
} from "../types/api";

export const authApi = {
  register: (email: string, password: string, fullName?: string) =>
    request<TokenPair>("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email,
        password,
        full_name: fullName ?? null,
      }),
    }),
  login: (email: string, password: string) =>
    request<TokenPair>("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    }),
  me: () => requestAuth<User>("/auth/me"),
  updateMe: (payload: { full_name?: string; preferred_language?: string }) =>
    requestAuth<User>("/users/me", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};

export const farmApi = {
  list: () => requestAuth<Page<Farm>>("/farms"),
  create: (name: string, areaHectares?: number) =>
    requestAuth<Farm>("/farms", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, area_hectares: areaHectares ?? null }),
    }),
  get: (farmId: string) => requestAuth<Farm>(`/farms/${farmId}`),
  delete: (farmId: string) =>
    requestAuth<unknown>(`/farms/${farmId}`, { method: "DELETE" }),
};

export const plotApi = {
  listForFarm: (farmId: string) =>
    requestAuth<Page<Plot>>(`/farms/${farmId}/plots`),
  create: (farmId: string, name: string, areaHectares?: number) =>
    requestAuth<Plot>(`/farms/${farmId}/plots`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, area_hectares: areaHectares ?? null }),
    }),
  get: (plotId: string) => requestAuth<Plot>(`/plots/${plotId}`),
  delete: (plotId: string) =>
    requestAuth<unknown>(`/plots/${plotId}`, { method: "DELETE" }),
};

export const sensorApi = {
  listForPlot: (plotId: string) =>
    requestAuth<{ items: SensorDeviceOut[] }>(`/plots/${plotId}/sensors`),
  register: (plotId: string, metric: SensorMetric) =>
    requestAuth<SensorDeviceOut>(`/plots/${plotId}/sensors`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ metric }),
    }),
  patchStatus: (deviceId: string, status: string) =>
    requestAuth<SensorDeviceOut>(`/sensors/${deviceId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),
};

export const readingApi = {
  forPlot: (plotId: string, metric?: SensorMetric) =>
    requestAuth<Page<SensorReadingOut>>(
      `/plots/${plotId}/readings?limit=60${metric ? `&metric=${metric}` : ""}`,
    ),
};

export const alertApi = {
  mine: (resolved?: boolean) =>
    requestAuth<Page<SensorAlertOut>>(
      `/alerts?limit=20${resolved === undefined ? "" : `&resolved=${resolved}`}`,
    ),
  forFarm: (farmId: string) =>
    requestAuth<Page<SensorAlertOut>>(`/alerts/farms/${farmId}`),
  forPlot: (plotId: string) =>
    requestAuth<Page<SensorAlertOut>>(`/alerts/plots/${plotId}`),
  resolve: (alertId: string) =>
    requestAuth<SensorAlertOut>(`/alerts/${alertId}/resolve`, { method: "POST" }),
};
