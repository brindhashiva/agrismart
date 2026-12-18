// Shared API response types, mirrored from backend Pydantic schemas.

import type { SensorAlertOut, SensorDeviceOut, SensorReadingOut } from "./api-sensors";

export type { SensorAlertOut, SensorDeviceOut, SensorReadingOut };

export interface HealthLive {
  status: "ok";
  service: string;
  version: string;
  environment: string;
}

export interface ComponentStatus {
  component: string;
  status: "ok" | "unavailable";
  detail?: string | null;
}

export interface HealthReady {
  status: "ok" | "unavailable";
  components: ComponentStatus[];
}

export interface ApiIndex {
  version: string;
  modules: string[];
}

export interface ApiProblem {
  type: string;
  title: string;
  status: number;
  detail: string;
  trace_id: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: string;
  preferred_language: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Farm {
  id: string;
  name: string;
  latitude: number | null;
  longitude: number | null;
  area_hectares: number | null;
  soil_type_baseline: string | null;
  address_region: string | null;
  created_at: string;
}

export interface Plot {
  id: string;
  farm_id: string;
  name: string;
  area_hectares: number | null;
  soil_ph: number | null;
  soil_n: number | null;
  soil_p: number | null;
  soil_k: number | null;
  soil_organic_carbon: number | null;
  created_at: string;
}

export interface Page<T> {
  items: T[];
  total: number;
}

export const SENSOR_METRICS = [
  "soil_moisture",
  "soil_temperature",
  "air_temperature",
  "air_humidity",
  "light",
  "rainfall",
  "ph",
  "npk_n",
  "npk_p",
  "npk_k",
  "co2",
] as const;

export type SensorMetric = (typeof SENSOR_METRICS)[number];
