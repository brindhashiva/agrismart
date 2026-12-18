/**
 * Time-series chart for a single sensor metric.
 *
 * Uses Chart.js / react-chartjs-2.  Every datum carries the data_source field;
 * simulated readings render with an amber dashed line so the chart never looks
 * like real hardware data at a glance.  Hardware readings (future) render as a
 * solid green line.  Mixed sources (would be unusual but possible after hardware
 * handover) each point is coloured individually via pointBorderColor.
 */

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
  type ChartOptions,
} from "chart.js";
import { Line } from "react-chartjs-2";
import { useTranslation } from "react-i18next";

import type { SensorReadingOut } from "../../types/api";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
);

export interface ReadingChartProps {
  readings: SensorReadingOut[];
  metric: string;
  unit: string;
  /** If all readings are simulated a note is shown instead of hiding it. */
  dataSource?: "simulated" | "hardware" | "mixed";
}

function formatTime(isoString: string): string {
  const date = new Date(isoString);
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function ReadingChart({
  readings,
  metric,
  unit,
  dataSource,
}: ReadingChartProps) {
  const { t } = useTranslation();

  const sorted = [...readings].sort(
    (a, b) =>
      new Date(a.recorded_at).getTime() - new Date(b.recorded_at).getTime(),
  );

  const labels = sorted.map((r) => formatTime(r.recorded_at));
  const values = sorted.map((r) => r.value);

  const isSimulated = dataSource !== "hardware";
  const lineColor = isSimulated ? "#c97a1e" : "#1b4332";
  const borderDash: number[] = isSimulated ? [5, 4] : [];

  const pointColors = sorted.map((r) =>
    r.data_source === "hardware" ? "#1b4332" : "#c97a1e",
  );

  const data = {
    labels,
    datasets: [
      {
        label: `${metric} (${unit})`,
        data: values,
        borderColor: lineColor,
        backgroundColor: "transparent",
        borderDash,
        pointBorderColor: pointColors,
        pointBackgroundColor: pointColors,
        pointRadius: 3,
        tension: 0.3,
      },
    ],
  };

  const options: ChartOptions<"line"> = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          afterLabel: (ctx) => {
            const src = sorted[ctx.dataIndex]?.data_source;
            return src === "simulated"
              ? t("iot.simulatedTooltip")
              : "";
          },
        },
      },
    },
    scales: {
      y: {
        grid: { color: "#e7f1e9" },
        ticks: { color: "#5b6b62" },
      },
      x: {
        grid: { display: false },
        ticks: { color: "#5b6b62", maxTicksLimit: 8 },
      },
    },
  };

  return (
    <div className="chart-wrapper">
      {isSimulated && (
        <p className="simulated-notice">
          ⚠ {t("iot.simulatedChartNotice")}
        </p>
      )}
      <div style={{ height: 220 }}>
        <Line data={data} options={options} />
      </div>
    </div>
  );
}
