import type { BendingResponse, CompressionResponse, StageFrameOut, TensionResponse } from "../api/types";
import { formatFixed, formatRatio, kn, knM } from "../lib/format";
import {
  bendingView,
  compressionView,
  mirrorFrame,
  tensionView,
  type StageView,
} from "../lib/stage";
import type { Result } from "../workspace/status";
import type { LoadCase } from "../workspace/model";

/** The stage view of a load case's answer: tension, compression and bending only. */
export function stageViewOf(loadCase: LoadCase, data: Result | null): StageView | null {
  if (data === null) return null;
  switch (loadCase) {
    case "tension":
      return tensionView(data as TensionResponse);
    case "compression":
      return compressionView(data as CompressionResponse);
    case "bending":
      return bendingView(data as BendingResponse);
    case "combined":
      return null;
  }
}

/** The slider holds a share (0 to 1) of the way along the frames; it lands on the engine's frame at that share. */
export function frameIndex(count: number, share: number): number {
  if (count <= 1) return 0;
  return Math.min(count - 1, Math.max(0, Math.round(share * (count - 1))));
}

export function shareOfIndex(count: number, index: number): number {
  return count <= 1 ? 0 : index / (count - 1);
}

/** The frame as the drawings show it: hogging turns the engine's sagging frame over. */
export function drawnFrame(frame: StageFrameOut, hogging: boolean): StageFrameOut {
  return hogging ? mirrorFrame(frame) : frame;
}

/** The largest stress and strain ratio any frame reaches: they fix the scales of the panels for the whole slider. */
export function scalesOf(frames: StageFrameOut[]): { stressTop: number; limitRatio: number } {
  const peak = (values: number[]) => Math.max(...values.map(Math.abs));
  return {
    stressTop: Math.max(...frames.map((f) => Math.max(Math.abs(f.stress), peak(f.stress_profile)))),
    limitRatio: Math.max(...frames.map((f) => Math.max(f.ratio, peak(f.strain_profile)))),
  };
}

/** "3.4 x first yield, M = 41.2 kN m": the strain of the frame and the engine's resistance value of that frame. */
export function readoutOf(frame: StageFrameOut, hogging: boolean): string {
  const strain = frame.ratio === 0 ? "unloaded" : `${formatRatio(frame.ratio)} × first yield`;
  if (frame.resistance !== null) {
    return `${strain}, M = ${hogging ? "−" : ""}${formatFixed(knM(frame.resistance), 1)} kN·m`;
  }
  // the engine's frame force is σ A: γ_M0 is not applied, so it differs from the design resistance in the header
  if (frame.axial_force != null) return `${strain}, N = ${formatFixed(kn(Math.abs(frame.axial_force)), 1)} kN before γ_M0`;
  return `${strain}, σ = ${formatFixed(Math.abs(frame.stress), 1)} N/mm²`;
}

export type TrackMark = { key: string; share: number; label: string | null };

/**
 * The marks along the slider, at the engine's own frames: "unloaded", "first yield" (and "passes M_pl" in bending), "limit".
 * A label is left off where it would sit on its neighbour; its tick stays.
 */
export function trackMarks(frames: StageFrameOut[]): TrackMark[] {
  const count = frames.length;
  const marks: TrackMark[] = [];
  frames.forEach((frame, index) => {
    for (const mark of frame.marks) {
      const share = shareOfIndex(count, index);
      const label = mark === "unloaded" ? "unloaded" : mark === "first_yield" ? "first yield" : mark === "passes_mpl" ? "passes M_pl" : "limit";
      marks.push({ key: `${mark}-${index}`, share, label });
    }
  });
  const near = 0.11;
  const first = marks.find((m) => m.label === "first yield");
  return marks.map((mark, i) => {
    if (mark.label === "unloaded" && first && first.share - mark.share < near) return { ...mark, label: null };
    if (mark.label === "passes M_pl") {
      const before = marks[i - 1];
      const after = marks[i + 1];
      if ((before && mark.share - before.share < near && before.label !== null) || (after && after.share - mark.share < near)) return { ...mark, label: null };
    }
    return mark;
  });
}
