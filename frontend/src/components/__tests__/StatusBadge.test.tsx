import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { StatusBadge } from "../common/StatusBadge";

describe("StatusBadge", () => {
  it("renders the label text", () => {
    render(<StatusBadge tone="ok" label="Connected" />);
    expect(screen.getByText("Connected")).toBeTruthy();
  });

  it("applies the ok class for ok tone", () => {
    const { container } = render(
      <StatusBadge tone="ok" label="OK" />,
    );
    expect(container.firstElementChild?.className).toContain("badge--ok");
  });

  it("applies the unavailable class for unavailable tone", () => {
    const { container } = render(
      <StatusBadge tone="unavailable" label="Down" />,
    );
    expect(container.firstElementChild?.className).toContain("badge--unavailable");
  });

  it("applies the planned class for planned tone", () => {
    const { container } = render(
      <StatusBadge tone="planned" label="Soon" />,
    );
    expect(container.firstElementChild?.className).toContain("badge--planned");
  });
});
