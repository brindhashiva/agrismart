// Typed HTTP client for the AgriSmart backend (/api/v1).
// Unauthenticated calls go through request(); authenticated calls go through
// requestAuth(), which attaches the stored bearer token and attempts one silent
// refresh-and-retry on 401 before surfacing the failure.

import type { ApiIndex, HealthLive, HealthReady } from "../types/api";
import { tokenStore } from "./tokenStore";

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

export async function request<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      headers: { Accept: "application/json", ...init?.headers },
      ...init,
    });
  } catch {
    throw new ApiError("Cannot reach the AgriSmart API service.", 0);
  }
  return parseResponse<T>(response);
}

export async function requestAuth<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const token = tokenStore.access;
  const headers = {
    ...(init?.headers as Record<string, string> | undefined),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...headers },
    });
  } catch {
    throw new ApiError("Cannot reach the AgriSmart API service.", 0);
  }

  if (response.status === 401 && tokenStore.refresh) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      return requestAuth<T>(path, init);
    }
  }
  return parseResponse<T>(response);
}

async function tryRefresh(): Promise<boolean> {
  const refresh = tokenStore.refresh;
  if (!refresh) {
    return false;
  }
  try {
    const response = await fetch(`${BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!response.ok) {
      tokenStore.clear();
      return false;
    }
    const pair = (await response.json()) as {
      access_token: string;
      refresh_token: string;
    };
    tokenStore.set(pair.access_token, pair.refresh_token);
    return true;
  } catch {
    return false;
  }
}

async function parseResponse<T>(response: Response): Promise<T> {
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
      // Non-JSON error body; keep the generic message.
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
