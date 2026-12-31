import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { DeformationResponse } from "../api/types";
import deformationFixture from "../test/fixtures/deformation.json";
import { SlendernessChart } from "./SlendernessView";
import { ticksIn, useChartZoom, ZoomBox, ZoomTools } from "./zoom";

afterEach(cleanup);

const answer = deformationFixture as unknown as DeformationResponse;
// the slenderness chart: 960 x 440, plot from x 64 to 936 and y 24 to 390
const PLOT = { left: 64, right: 936, top: 24, bottom: 390 };

/** jsdom has no layout: the svg is drawn at its viewBox size, so a client pixel is one svg unit. */
function sized(svg: Element, width = 960, height = 440) {
  (svg as SVGSVGElement).getBoundingClientRect = () => ({ left: 0, top: 0, width, height, right: width, bottom: height, x: 0, y: 0, toJSON: () => ({}) });
}

function dragOn(svg: Element, from: [number, number], to: [number, number]) {
  fireEvent.pointerDown(svg, { clientX: from[0], clientY: from[1], button: 0, pointerType: "mouse", pointerId: 1 });
  fireEvent.pointerMove(svg, { clientX: to[0], clientY: to[1], pointerId: 1 });
  fireEvent.pointerUp(svg, { clientX: to[0], clientY: to[1], pointerId: 1 });
}

/** The tick labels under the x axis (below the plot) and left of the y axis. */
function ticks(svg: Element) {
  const nums = [...svg.querySelectorAll("text.num")];
  const x = nums.filter((t) => Number(t.getAttribute("y")) > PLOT.bottom).map((t) => Number(t.textContent));
  const y = nums.filter((t) => Number(t.getAttribute("x")) < PLOT.left).map((t) => Number(t.textContent));
  return { x, y };
}

describe("ticksIn", () => {
  it("gives round values inside the range, for a range that does not start at zero", () => {
    expect(ticksIn(0, 1, 5)).toEqual([0, 0.2, 0.4, 0.6, 0.8, 1]);
    expect(ticksIn(0.3, 1.7, 5)).toEqual([0.5, 1, 1.5]);
    expect(ticksIn(12.25, 12.9, 4)).toEqual([12.4, 12.6, 12.8]);
  });
});

describe("zoom on a chart", () => {
  it("is offered only where asked (the home page draws the chart without it)", () => {
    render(<SlendernessChart answer={answer} />);
    expect(screen.queryByRole("group", { name: /Zoom/ })).toBeNull();
  });

  it("zooms into a dragged box: the axes redraw for it, and Reset shows the whole chart", () => {
    render(<SlendernessChart answer={answer} zoomable />);
    const svg = screen.getByRole("img", { name: /allowed strain against the relative slenderness/ });
    sized(svg);
    const before = ticks(svg);
    const reset = screen.getByRole("button", { name: "Reset" });
    expect(reset).toBeDisabled();

    // the left third of the plot, the lower half of its height
    const third = PLOT.left + (PLOT.right - PLOT.left) / 3;
    const half = (PLOT.top + PLOT.bottom) / 2;
    dragOn(svg, [PLOT.left + 2, half], [third, PLOT.bottom - 2]);
    const after = ticks(svg);
    expect(Math.max(...after.x)).toBeLessThan(Math.max(...before.x) / 2);
    expect(Math.max(...after.y)).toBeLessThan(Math.max(...before.y));
    expect(reset).toBeEnabled();
    expect(svg.querySelector("[clip-path]")).not.toBeNull(); // the curves are clipped to the plot

    fireEvent.click(reset);
    expect(ticks(svg)).toEqual(before);
  });

  it("zooms x only on a flat drag, and a click is not a zoom", () => {
    render(<SlendernessChart answer={answer} zoomable />);
    const svg = screen.getByRole("img", { name: /allowed strain/ });
    sized(svg);
    const before = ticks(svg);
    dragOn(svg, [300, 200], [302, 201]);
    expect(ticks(svg)).toEqual(before);
    dragOn(svg, [PLOT.left + 10, 200], [500, 203]);
    const after = ticks(svg);
    expect(after.y).toEqual(before.y);
    expect(after.x).not.toEqual(before.x);
  });

  it("zooms in and out by the buttons, no further out than the whole chart; a double click resets", () => {
    render(<SlendernessChart answer={answer} zoomable />);
    const svg = screen.getByRole("img", { name: /allowed strain/ });
    sized(svg);
    const before = ticks(svg);
    fireEvent.click(screen.getByRole("button", { name: "Zoom in" }));
    expect(ticks(svg)).not.toEqual(before);
    fireEvent.click(screen.getByRole("button", { name: "Zoom out" }));
    expect(ticks(svg)).toEqual(before);
    expect(screen.getByRole("button", { name: "Reset" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Zoom in" }));
    fireEvent.doubleClick(svg);
    expect(ticks(svg)).toEqual(before);
  });

  it("pans in Pan mode: the drag moves the values under the axes", () => {
    render(<SlendernessChart answer={answer} zoomable />);
    const svg = screen.getByRole("img", { name: /allowed strain/ });
    sized(svg);
    fireEvent.click(screen.getByRole("button", { name: "Zoom in" }));
    const zoomed = ticks(svg);
    fireEvent.click(screen.getByRole("button", { name: "Pan" }));
    dragOn(svg, [500, 200], [700, 200]); // to the right: lower values come into view
    const panned = ticks(svg);
    expect(Math.min(...panned.x)).toBeLessThan(Math.min(...zoomed.x));
    expect(panned.y).toEqual(zoomed.y);
  });
});

function Drawing() {
  const zoom = useChartZoom({ kind: "view", full: { x0: 0, x1: 800, y0: 0, y1: 400 } });
  return (
    <>
      <ZoomTools zoom={zoom} what="drawing" />
      <svg ref={zoom.svg} {...zoom.handlers} viewBox={zoom.viewBox} role="img" aria-label="drawing">
        <ZoomBox zoom={zoom} />
      </svg>
    </>
  );
}

describe("zoom on a drawing", () => {
  it("magnifies the dragged box and keeps the proportions of the drawing", () => {
    render(<Drawing />);
    const svg = screen.getByRole("img", { name: "drawing" });
    sized(svg, 800, 400);
    expect(svg.getAttribute("viewBox")).toBe("0 0 800 400");
    dragOn(svg, [100, 100], [300, 120]); // wide and flat: the height grows to keep 2 : 1
    const [x, y, w, h] = svg.getAttribute("viewBox")!.split(" ").map(Number);
    expect(w).toBeCloseTo(200);
    expect(h).toBeCloseTo(100);
    expect(x).toBeCloseTo(100);
    expect(y + h / 2).toBeCloseTo(110); // about the centre of the box
    fireEvent.click(screen.getByRole("button", { name: "Reset" }));
    expect(svg.getAttribute("viewBox")).toBe("0 0 800 400");
  });
});
