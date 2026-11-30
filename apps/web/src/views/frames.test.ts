import { describe, expect, it } from "vitest";
import type { BendingResponse, StageFrameOut } from "../api/types";
import bending from "../test/fixtures/bending_template.json";
import { niceCeil, niceTicks, plainSymbols, xAtY, yAt, clipX } from "./chart";
import { frameIndex, readoutOf, scalesOf, shareOfIndex, trackMarks } from "./frames";

const frames = (bending as unknown as BendingResponse).frames.frames;

describe("the slider and its frames", () => {
  it("lands on an engine frame at every share and keeps the share of an index", () => {
    expect(frameIndex(frames.length, 0)).toBe(0);
    expect(frameIndex(frames.length, 1)).toBe(frames.length - 1);
    expect(frameIndex(frames.length, 0.5)).toBe(Math.round((frames.length - 1) / 2));
    expect(frameIndex(1, 0.7)).toBe(0);
    expect(shareOfIndex(frames.length, frames.length - 1)).toBe(1);
  });

  it("reads the strain and the engine's moment of a frame", () => {
    expect(readoutOf(frames[0], false)).toBe("unloaded, M = 0.0 kN·m");
    expect(readoutOf(frames[frames.length - 1], false)).toMatch(/^[\d.]+ × first yield, M = [\d.]+ kN·m$/);
    expect(readoutOf(frames[frames.length - 1], true)).toContain("M = −");
    const uniform: StageFrameOut = { ...frames[3], resistance: null, axial_force: 598200 };
    expect(readoutOf(uniform, false)).toMatch(/, N = 598\.2 kN before γ_M0$/);
    expect(readoutOf({ ...uniform, axial_force: null }, false)).toMatch(/, σ = [\d.]+ N\/mm²$/);
  });

  it("scales the panels by the largest frame", () => {
    const { stressTop, limitRatio } = scalesOf(frames);
    expect(stressTop).toBeGreaterThanOrEqual(Math.abs(frames[frames.length - 1].stress));
    expect(limitRatio).toBeGreaterThanOrEqual(frames[frames.length - 1].ratio);
  });

  it("puts the marks at the engine's frames and leaves off a label that would crowd another", () => {
    const marks = trackMarks(frames);
    const first = marks.find((m) => m.key.startsWith("first_yield"))!;
    expect(first.share).toBeGreaterThan(0);
    expect(marks.find((m) => m.key.startsWith("limit"))!.share).toBe(1);
    expect(marks.find((m) => m.key.startsWith("unloaded"))!.label).toBe(first.share < 0.11 ? null : "unloaded");
    expect(marks.find((m) => m.key.startsWith("first_yield"))!.label).toBe("first yield");
  });
});

describe("chart helpers", () => {
  const line: [number, number][] = [[0, 0], [1, 100], [3, 200]];
  it("reads a polyline between its points, both ways", () => {
    expect(yAt(line, 2)).toBe(150);
    expect(xAtY(line, 150)).toBe(2);
    expect(yAt(line, 9)).toBe(200);
    expect(xAtY(line, -5)).toBe(0);
    expect(clipX(line, 0.5, 2)).toEqual([[0.5, 50], [1, 100], [2, 150]]);
  });
  it("chooses round ticks", () => {
    expect(niceTicks(300, 5)).toEqual([0, 100, 200, 300]);
    expect(niceCeil(237, 5)).toBe(250);
    expect(niceTicks(0)).toEqual([0]);
  });
  it("writes the engine's HTML subscripts as symbols", () => {
    expect(plainSymbols("ε<sub>y</sub>, f<sub>y</sub> = 210")).toBe("ε_y, f_y = 210");
  });
});
