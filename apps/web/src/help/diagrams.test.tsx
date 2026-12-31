import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  BendingDiagram,
  ClassesDiagram,
  CsmCurveDiagram,
  FailureKindsDiagram,
  MomentRotationDiagram,
  NeutralAxisShiftDiagram,
  PlateDiagram,
  SectionDiagram,
  TensionDiagram,
} from "./diagrams";

/** The points of an SVG polygon as [x, y] pairs. */
const points = (polygon: Element | null): [number, number][] =>
  (polygon?.getAttribute("points") ?? "")
    .trim()
    .split(/\s+/)
    .map((pair) => pair.split(",").map(Number) as [number, number]);

describe("the Help sketches agree with the mechanics they explain", () => {
  it("draws local buckling as wrinkled walls of a short tube, not as a bowing member", () => {
    const { container } = render(<FailureKindsDiagram />);
    expect(container.querySelector("title")?.textContent).toBe("Overall buckling, local buckling and plastic bending");
    // six half-wave panels (two walls, three half waves), light and dark alternating
    const panels = [...container.querySelectorAll("polygon")].filter((p) => (p.getAttribute("style") ?? "").includes("--color-neutral-"));
    expect(panels).toHaveLength(6);
    const fills = panels.map((p) => p.getAttribute("style"));
    expect(new Set(fills).size).toBe(2);
    expect(container.textContent).toContain("≈ b");
    expect(container.textContent).toContain("at a crest");
    // overall buckling: one half wave over L; plastic bending: the PNA between the two f_y blocks
    expect(container.textContent).toContain("L");
    expect(container.textContent).toContain("PNA");
    expect(container.querySelector(".dg-comp-block")).not.toBeNull();
    expect(container.querySelector(".dg-tens-block")).not.toBeNull();
    expect(container.querySelector("figcaption")?.textContent).toMatch(/Concept, not to scale\./);
  });

  it("puts the load on the hinge of the plastic mechanism", () => {
    const { container } = render(<FailureKindsDiagram />);
    const hinge = [...container.querySelectorAll("circle.dg-orange-fill")][0];
    const cy = Number(hinge.getAttribute("cy"));
    const r = Number(hinge.getAttribute("r"));
    const load = [...container.querySelectorAll("line.dg-load")].find((l) => l.getAttribute("x1") === hinge.getAttribute("cx"));
    expect(load).toBeDefined();
    expect(cy - r - Number(load!.getAttribute("y2"))).toBeLessThanOrEqual(3);
  });

  it("balances the CSM stress block of the T-section: the drawn axis is where the compression and tension forces are equal", () => {
    const { container } = render(<NeutralAxisShiftDiagram />);
    // the T drawn: flange 100 wide from y = 50 to 64, web 10 wide from 64 to 200
    const width = (y: number) => (y < 64 ? 100 : 10);
    const comp = points([...container.querySelectorAll(".dg-comp-block")].find((p) => p.tagName === "polygon") ?? null);
    const tens = points([...container.querySelectorAll(".dg-tens-block")].find((p) => p.tagName === "polygon") ?? null);
    const axisX = 445;
    // each block is drawn from the axis point along its outer edge (axis, yield fibre, extreme fibre), then back along the axis line
    const axisY = comp[0][1];
    expect(tens[0]).toEqual([axisX, axisY]);
    const stressAlong = (poly: [number, number][], y: number) => {
      const edge = poly.slice(0, 3);
      for (let i = 0; i + 1 < edge.length; i += 1) {
        const [x1, y1] = edge[i];
        const [x2, y2] = edge[i + 1];
        if (y >= Math.min(y1, y2) && y <= Math.max(y1, y2)) return Math.abs(x1 + ((y - y1) * (x2 - x1)) / (y2 - y1) - axisX);
      }
      return 0;
    };
    let c = 0;
    let t = 0;
    for (let y = 50.05; y < 200; y += 0.1) {
      if (y < axisY) c += stressAlong(comp, y) * width(y) * 0.1;
      else t += stressAlong(tens, y) * width(y) * 0.1;
    }
    expect(Math.abs(c - t) / c).toBeLessThan(0.03);
    // and the axis lies between the plastic axis (y = 64) and the elastic axis (y = 94)
    const csmAxis = [...container.querySelectorAll("line.dg-axisline")].map((l) => Number(l.getAttribute("y1")));
    for (const y of csmAxis) {
      expect(y).toBeGreaterThan(64);
      expect(y).toBeLessThan(94);
    }
  });

  it("gives class 1 and class 2 the same capacity (M_pl), class 3 M_el, and draws class 4 falling", () => {
    const { container } = render(<ClassesDiagram />);
    const steps = [...container.querySelectorAll("path.dg-grey")].map((p) => p.getAttribute("d"))[0]!;
    expect(steps.startsWith("M 70 130 L 300 130 L 300 178 L 410 178 C")).toBe(true);
    expect(container.textContent).toContain("M");
  });

  it("stops a slender section under the CSM on the elastic line below M_el", () => {
    const { container } = render(<MomentRotationDiagram />);
    const dots = [...container.querySelectorAll("circle.dg-blue-fill")].map((c) => [Number(c.getAttribute("cx")), Number(c.getAttribute("cy"))]);
    const slender = dots.reduce((low, dot) => (dot[1] > low[1] ? dot : low));
    expect(slender[1]).toBeGreaterThan(158); // below the M_el line
    // on the elastic line from (70, 280) to (130, 158)
    expect(280 - ((slender[0] - 70) * 122) / 60).toBeCloseTo(slender[1], 0);
  });

  it("starts the real stainless curve along E and keeps it under the elastic line", () => {
    const { container } = render(<CsmCurveDiagram />);
    const d = container.querySelector("path.dg-real")!.getAttribute("d")!;
    const [x0, y0, x1, y1] = d.match(/-?[\d.]+/g)!.map(Number);
    expect([x0, y0]).toEqual([70, 280]);
    // the first control point lies on the elastic line of slope (280 - 150) / (140 - 70)
    expect(y0 - y1).toBeCloseTo(((x1 - x0) * 130) / 70, 0);
  });

  it("draws one half wave across a plate held on both long edges", () => {
    const { container } = render(<PlateDiagram />);
    const d = container.querySelector("path.dg-real")!.getAttribute("d")!;
    expect(d.match(/C/g)).toHaveLength(1);
  });

  it("makes the web the most slender plate when it is said to govern", () => {
    const { container } = render(<SectionDiagram />);
    const web = container.querySelector(".dg-plate-governing")!;
    const flange = container.querySelector("rect.dg-plate:not(.dg-plate-governing)")!;
    const webSlenderness = Number(web.getAttribute("height")) / Number(web.getAttribute("width")) / 2; // c/t over sqrt(k = 4)
    const outstand = (Number(flange.getAttribute("width")) - Number(web.getAttribute("width"))) / 2;
    const flangeSlenderness = outstand / Number(flange.getAttribute("height")) / Math.sqrt(0.43);
    expect(webSlenderness).toBeGreaterThan(flangeSlenderness);
  });

  it("puts the tension design point on the hardening line", () => {
    const { container } = render(<TensionDiagram />);
    const dot = container.querySelector("circle.dg-orange-fill")!;
    const x = Number(dot.getAttribute("cx"));
    const y = Number(dot.getAttribute("cy"));
    // the hardening line from (350, 170) to (500, 80)
    expect(170 - ((x - 350) * 90) / 150).toBeCloseTo(y, 5);
  });

  it("draws the bending moment as a turn about the y-y axis, not in the plane of the section", () => {
    const { container } = render(<BendingDiagram />);
    const moment = container.querySelector("path.dg-load")!.getAttribute("d")!;
    // an elliptical arc around the axis line at y = 139
    expect(moment).toMatch(/A 6 14 0 1 1/);
    const ys = moment.match(/-?[\d.]+/g)!.map(Number);
    expect(ys[1]).toBeLessThan(139);
    expect(ys[ys.length - 1]).toBeGreaterThan(139);
  });
});
