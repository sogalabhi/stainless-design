import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { SignatureOut } from "../api/types";
import { logTicks, SignatureChart } from "./SignatureChart";

afterEach(cleanup);

/** A curve with a local minimum at 80 mm and a distortional one at 700 mm, the local scale ending at 300 mm. */
const signature: SignatureOut = {
  load_case: "compression",
  half_wavelengths: [10, 20, 40, 80, 160, 300, 700, 2000, 6000],
  critical_stresses: [2400, 900, 330, 209.2, 260, 240, 190, 300, 80],
  minima: [
    { half_wavelength: 80, critical_stress: 209.2, scale: "local scale", used: true },
    { half_wavelength: 700, critical_stress: 190, scale: "distortional or global scale", used: false },
  ],
  local_scale_limit: 300,
  half_wavelength_cs: 80,
  rule: "first minimum of the signature curve at local scale (half-wavelength at most 3 times the largest plate width)",
  nodes: [],
  solver: "pyCUFSM 0.2.0",
  notes: [],
};

describe("logTicks", () => {
  it("puts 1, 2 and 5 of each decade inside the range", () => {
    expect(logTicks(1, 3).map((v) => Math.round(10 ** v))).toEqual([10, 20, 50, 100, 200, 500, 1000]);
  });

  it("falls back to plain ticks when the zoom is narrower than a 1-2-5 step", () => {
    const ticks = logTicks(Math.log10(60), Math.log10(90)).map((v) => Math.round(10 ** v));
    expect(ticks.length).toBeGreaterThanOrEqual(3);
    expect(ticks.every((v) => v >= 60 && v <= 90)).toBe(true);
  });
});

describe("the signature curve", () => {
  it("marks the minimum taken as σ_cr,cs, the other minimum and the local-scale limit", () => {
    render(<SignatureChart signature={signature} />);
    const chart = screen.getByRole("img", { name: /signature curve/ });
    expect(chart).toHaveTextContent("σcr,cs");
    expect(chart).toHaveTextContent("distortional or global scale");
    expect(chart).toHaveTextContent("local scale up to 300 mm");
    expect(document.querySelector(".branch")).toHaveTextContent("σcr,cs = 209.2 N/mm² at ℓcr,cs = 80.0 mm: the first minimum of the signature curve at local scale");
  });

  it("zooms like the other charts", () => {
    render(<SignatureChart signature={signature} zoomable />);
    expect(screen.getByRole("button", { name: "Reset" })).toBeDisabled();
    screen.getByRole("button", { name: "Zoom in" }).click();
  });
});
