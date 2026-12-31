import type { StageFrameOut } from "../api/types";

/**
 * Drawing geometry of the home page's beam: a length under one constant moment, bent into an arc, with the engine's
 * stress profile standing on its cut end. The curvature follows the strain of the frame and is exaggerated; nothing
 * here is an engineering value.
 */
export const BEAM = { cx: 340, y: 178, length: 520, half: 66, stress: 0.42, bend: 0.62 };

type P = [number, number];
export type Bent = { at: (s: number, u: number, out?: number) => P };

/** `share` is the strain of the frame over the strain at the limit. s runs from -1 to 1 along the beam, u from -1 (bottom) to 1 (top). */
export function bent(share: number): Bent {
  const theta = BEAM.bend * share;
  const half = BEAM.length / 2;
  if (theta < 1e-4) return { at: (s, u, out = 0) => [BEAM.cx + s * half + out, BEAM.y - u * BEAM.half] };
  const radius = BEAM.length / theta;
  const sag = radius * (1 - Math.cos(theta / 2));
  const yc = BEAM.y + sag / 2 - radius;
  return {
    at: (s, u, out = 0) => {
      const phi = (s * theta) / 2;
      const r = radius - u * BEAM.half;
      return [BEAM.cx + r * Math.sin(phi) + out * Math.cos(phi), yc + r * Math.cos(phi) - out * Math.sin(phi)];
    },
  };
}

const d = (points: P[]) => points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join("");

export function fibre(b: Bent, u: number): string {
  return d(Array.from({ length: 33 }, (_, i) => b.at(-1 + i / 16, u)));
}

export function band(b: Bent, u1: number, u2: number): string {
  const s = Array.from({ length: 33 }, (_, i) => -1 + i / 16);
  return `${d([...s.map((v) => b.at(v, u1)), ...s.reverse().map((v) => b.at(v, u2))])}Z`;
}

/** The depths at which the engine's profile reaches f_y, bottom and top; null while the section is elastic. */
export function yieldDepths(frame: StageFrameOut, fy: number): { bottom: number; top: number } | null {
  const inside = frame.depth.filter((_, i) => Math.abs(Math.abs(frame.stress_profile[i]) - fy) < 1e-3);
  if (frame.stress_over_yield === null || inside.length === 0) return null;
  return { bottom: Math.min(...inside), top: Math.max(...inside) };
}

export type Block = { compression: string; tension: string; above: string[] };

/** The stress on the cut end, drawn outward: up to f_y in the load colour, the part above f_y on its own. */
export function stressBlock(b: Bent, frame: StageFrameOut, fy: number): Block {
  const neutral = frame.neutral_depth ?? 0;
  const points = frame.depth.map((u, i) => ({ u, stress: Math.abs(frame.stress_profile[i]) }));
  const side = (keep: (u: number) => boolean) => {
    const mine = points.filter((p) => keep(p.u)).sort((p, q) => Math.abs(p.u - neutral) - Math.abs(q.u - neutral));
    const outline: P[] = [b.at(1, neutral), ...mine.map((p) => b.at(1, p.u, Math.min(p.stress, fy) * BEAM.stress))];
    if (mine.length) outline.push(b.at(1, mine[mine.length - 1].u));
    const over = mine.filter((p) => p.stress >= fy - 1e-3);
    const above = over.length > 1 ? `${d([...over.map((p) => b.at(1, p.u, fy * BEAM.stress)), ...over.reverse().map((p) => b.at(1, p.u, p.stress * BEAM.stress))])}Z` : null;
    return { fill: `${d(outline)}Z`, above };
  };
  const top = side((u) => u > neutral);
  const bottom = side((u) => u < neutral);
  return { compression: top.fill, tension: bottom.fill, above: [top.above, bottom.above].filter((x): x is string => x !== null) };
}
