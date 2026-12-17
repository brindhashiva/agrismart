// Registry of the 15 planned feature modules (documentation/PROJECT_ARCHITECTURE.md).
// Every entry gets a navigation link and a route; modules without an implementation
// render a Coming soon page. `status` records implementation truth: it flips to "live"
// only when the module's endpoint(s) exist behind it.

export type FeatureStatus = "planned" | "live";

export interface FeatureModule {
  readonly id: string;
  readonly route: string;
  readonly status: FeatureStatus;
  readonly group: "monitoring" | "intelligence" | "planning";
}

export const FEATURES: readonly FeatureModule[] = [
  { id: "iot-monitoring", route: "/modules/iot-monitoring", status: "planned", group: "monitoring" },
  { id: "crop-recommendation", route: "/modules/crop-recommendation", status: "planned", group: "intelligence" },
  { id: "disease-detection", route: "/modules/disease-detection", status: "planned", group: "intelligence" },
  { id: "ai-assistant", route: "/modules/ai-assistant", status: "planned", group: "intelligence" },
  { id: "decision-engine", route: "/modules/decision-engine", status: "planned", group: "intelligence" },
  { id: "explainability", route: "/modules/explainability", status: "planned", group: "intelligence" },
  { id: "fertilizer-recommendation", route: "/modules/fertilizer-recommendation", status: "planned", group: "planning" },
  { id: "irrigation-recommendation", route: "/modules/irrigation-recommendation", status: "planned", group: "planning" },
  { id: "disease-risk", route: "/modules/disease-risk", status: "planned", group: "intelligence" },
  { id: "weather-advisory", route: "/modules/weather-advisory", status: "planned", group: "monitoring" },
  { id: "anomaly-detection", route: "/modules/anomaly-detection", status: "planned", group: "monitoring" },
  { id: "voice-assistant", route: "/modules/voice-assistant", status: "planned", group: "intelligence" },
  { id: "digital-twin", route: "/modules/digital-twin", status: "planned", group: "planning" },
  { id: "what-if-simulation", route: "/modules/what-if-simulation", status: "planned", group: "planning" },
  { id: "crop-rotation", route: "/modules/crop-rotation", status: "planned", group: "planning" },
] as const;

export function findFeature(featureId: string): FeatureModule | undefined {
  return FEATURES.find((feature) => feature.id === featureId);
}
