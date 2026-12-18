// Optional live MQTT-over-WebSocket subscription with API polling fallback.
// The dashboard/plot pages poll the REST readings API regardless; MQTT only lowers
// latency when a broker (docker-compose Mosquitto, listener 9001) is reachable.

export interface LiveReadingEvent {
  device_key: string;
  metric: string;
  value: number;
  unit: string;
  recorded_at: string;
  data_source: "simulated" | "hardware";
}

type Listener = (reading: LiveReadingEvent) => void;

const WS_URL =
  import.meta.env.VITE_MQTT_WS_URL?.trim() || "ws://localhost:9001/mqtt";

export class LiveReadingSubscriber {
  private client: unknown | null = null;
  private listeners = new Set<Listener>();
  private stopped = false;
  mode: "mqtt" | "polling" = "polling";

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  async start(): Promise<void> {
    if (this.stopped) {
      return;
    }
    try {
      const mqtt = await import("mqtt");
      const client = mqtt.connect(WS_URL, { reconnectPeriod: 5_000 });
      this.client = client;
      client.on("connect", () => {
        this.mode = "mqtt";
        client.subscribe("agrismart/+/+/+/readings");
      });
      client.on("message", (_topic: string, payload: Uint8Array) => {
        try {
          const event = JSON.parse(
            new TextDecoder().decode(payload),
          ) as LiveReadingEvent;
          for (const listener of this.listeners) {
            listener(event);
          }
        } catch {
          // Malformed payload: ignore; polling remains authoritative.
        }
      });
      client.on("error", () => {
        this.mode = "polling";
      });
      client.on("close", () => {
        this.mode = "polling";
      });
    } catch {
      this.mode = "polling";
    }
  }

  stop(): void {
    this.stopped = true;
    const client = this.client as { end?: (force?: boolean) => void } | null;
    client?.end?.(true);
    this.client = null;
    this.listeners.clear();
  }
}
