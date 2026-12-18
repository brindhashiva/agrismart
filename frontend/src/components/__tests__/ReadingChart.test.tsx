/**
 * ReadingChart: render, lineage-labeling and data preparation tests.
 * Chart.js canvas elements do not render in jsdom, so we test the DOM output
 * and the simulated-data warning element, not canvas pixels.
 */
import { describe, it, expect, vi, beforeAll, beforeEach } from "vitest";
import { render } from "@testing-library/react";
import { I18nextProvider } from "react-i18next";
import i18n from "../../i18n";
import { ReadingChart } from "../charts/ReadingChart";
import type { SensorReadingOut } from "../../types/api";

// Chart.js requires a real canvas; stub getContext in jsdom.
beforeAll(() => {
  HTMLCanvasElement.prototype.getContext = vi.fn(() => null) as never;
});

beforeEach(() => {
  vi.restoreAllMocks();
});

function makeReading(
  value: number,
  dataSource: "simulated" | "hardware" = "simulated",
  offset = 0,
): SensorReadingOut {
  return {
    id: `r-${value}-${offset}`,
    device_id: "d1",
    plot_id: "p1",
    farm_id: "f1",
    metric: "soil_moisture",
    value,
    unit: "percent_vwc",
    recorded_at: new Date(Date.UTC(2026, 11, 17, 8, offset)).toISOString(),
    data_source: dataSource,
    quality: "good",
  };
}

function Wrapper({ children }: { children: React.ReactNode }) {
  return <I18nextProvider i18n={i18n}>{children}</I18nextProvider>;
}

describe("ReadingChart", () => {
  it("renders without crashing with no readings", () => {
    render(
      <Wrapper>
        <ReadingChart
          readings={[]}
          metric="soil_moisture"
          unit="percent_vwc"
          dataSource="simulated"
        />
      </Wrapper>,
    );
  });

  it("displays a simulated-data warning element for simulated readings", () => {
    const { container } = render(
      <Wrapper>
        <ReadingChart
          readings={[makeReading(30)]}
          metric="soil_moisture"
          unit="percent_vwc"
          dataSource="simulated"
        />
      </Wrapper>,
    );
    // The .simulated-notice element must be present for simulated data.
    const notice = container.querySelector(".simulated-notice");
    expect(notice).not.toBeNull();
  });

  it("does not display the simulated notice for hardware readings", () => {
    const { container } = render(
      <Wrapper>
        <ReadingChart
          readings={[makeReading(30, "hardware")]}
          metric="soil_moisture"
          unit="percent_vwc"
          dataSource="hardware"
        />
      </Wrapper>,
    );
    const notice = container.querySelector(".simulated-notice");
    expect(notice).toBeNull();
  });

  it("renders the chart wrapper for multiple readings", () => {
    const readings = Array.from({ length: 10 }, (_, i) =>
      makeReading(25 + i, "simulated", i),
    );
    const { container } = render(
      <Wrapper>
        <ReadingChart
          readings={readings}
          metric="soil_moisture"
          unit="percent_vwc"
          dataSource="simulated"
        />
      </Wrapper>,
    );
    expect(container.querySelector(".chart-wrapper")).not.toBeNull();
    expect(container.querySelector(".simulated-notice")).not.toBeNull();
  });
});
