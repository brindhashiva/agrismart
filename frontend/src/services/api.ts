// Typed HTTP client for the AgriSmart backend (/api/v1).
// Base URL priority: VITE_API_BASE_URL, then the dev-server proxy path /api/v1.

import type { ApiIndex, HealthLive, HealthReady } from "../types/api";

const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || "/api/v1";
const BASE_URL = RAW_BASE_URL.replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number;
  readonly traceId?: string;

  constructor(message: string, status: number, traceId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.traceId = traceId;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      headers: { Accept: "application/json", ...init?.headers },
      ...init,
    });
  } catch {
    throw new ApiError("Cannot reach the AgriSmart API service.", 0, undefined);
  }

  if (!response.ok) {
    let title = `Request failed with status ${response.status}`;
    let traceId: string | undefined;
    try {
      const problem = (await response.json()) as Partial<{
        title: string;
        trace_id: string;
      }>;
      title = problem.title ?? title;
      traceId = problem.trace_id;
    } catch {
      // Non-JSON error body; fall back to the generic message.
    }
    throw new ApiError(title, response.status, traceId);
  }

  return (await response.json()) as T;
}

export const api = {
  index: () => request<ApiIndex>(""),
  liveHealth: () => request<HealthLive>("/health/live"),
  readyHealth: () => request<HealthReady>("/health/ready"),
};
