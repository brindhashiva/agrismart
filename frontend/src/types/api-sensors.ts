// Sensor-domain API types (mirrors backend app/schemas/sensors.py).

export interface SensorDeviceOut {
  id: string;
  plot_id: string;
  device_key: string;
  device_type: string;
  metric: string;
  unit: string;
  data_source: string;
  status: string;
  calibrated_at: string | null;
  calibration_offset: number;
  calibration_scale: number;
  created_at: string;
}

export interface SensorReadingOut {
  id: string;
  device_id: string;
  plot_id: string;
  farm_id: string;
  metric: string | null;
  value: number;
  unit: string;
  recorded_at: string;
  data_source: "simulated" | "hardware";
  quality: string;
}

export interface SensorAlertOut {
  id: string;
  device_id: string;
  plot_id: string;
  farm_id: string;
  alert_type: string;
  severity: string;
  message: string;
  data_source: "simulated" | "hardware";
  observed_value: number | null;
  resolved_at: string | null;
  created_at: string;
}
