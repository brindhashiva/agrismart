// Shared API response types, mirrored from backend Pydantic schemas
// (app/schemas/health.py). Contract tests will keep these in sync as routers land.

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
