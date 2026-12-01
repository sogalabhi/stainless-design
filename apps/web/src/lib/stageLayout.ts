import { hardenedPolygon, profileAt, splitProfile, type ProfilePart } from "./stage";
import type { StageSection } from "./stageSection";

/**
 * Where everything stands on the Stage's 2D drawing: the section on the left and the strain and stress
 * panels beside it, all sharing one vertical depth axis (top, mid, bot), in SVG units. Pure
 * arrangement of the typed dimensions and the engine's profiles; no engineering value is made here.
 */
export type StageLayout = {
  /** px per mm of the section drawing (the section's height spans the depth axis) */
  scale: number;
  top: number;
  mid: number;
  bot: number;
  halfDepth: number;
  /** x of the section centre, the strain axis, the stress axis, and where the guide lines end */
  cx: number;
  ex: number;
  sx: number;
  gx: number;
  /** px per unit of ε/ε_y, and the ratio at the panel's outer tick */
  eu: number;
  ratioMax: number;
  /** px per N/mm², and the stress at the panel's outer tick */
  su: number;
  stressMax: number;
  /** x of the axis of the Forces column, drawn to the right of the stress panel when it is on */
  fx: number;
  /** px from the strain axis and the stress axis to the outer ticks of their panels */
  strainHalf: number;
  stressHalf: number;
  viewW: number;
  viewH: number;
};

const DEPTH = 300; // px: the depth axis when the section is as high as it is wide enough
const SECTION_MAX_WIDTH = 600;
const STRAIN_HALF = 100; // px from the strain axis to its outer tick
const STRESS_HALF = 150;
const TOP = 70;
const FORCES_WIDTH = 335; // extra width on the right for the Forces column: arrows, the two distances from the neutral axis and the lever arm

/** The tighter arrangement of the workspace canvas: the four panels fit about 1100 px, so the text stays readable when scaled. */
const COMPACT = { sectionMax: 360, strainHalf: 80, stressHalf: 110, left: 250, sectionMargin: 100, cx: 34, ex: 150, sx: 280, gx: 150, fx: 120, top: 64 };
const ceilTo = (value: number, step: number) => Math.max(step, Math.ceil(value / step - 1e-9) * step);

export function stageLayout(
  section: StageSection | null,
  /** the largest strain ratio the slider reaches */
  limitRatio: number,
  /** the largest stress the slider reaches, and f_y */
  stressTop: number,
  fy: number,
  /** the Forces column is on: the drawing is wider by its width */
  withForces = false,
  compact = false,
): StageLayout {
  const k = compact ? COMPACT : null;
  const top0 = k ? k.top : TOP;
  const strainHalf = k ? k.strainHalf : STRAIN_HALF;
  const stressHalf = k ? k.stressHalf : STRESS_HALF;
  let scale = 1;
  let depth = DEPTH;
  let sectionWidth = 0;
  if (section && section.width > 0 && section.height > 0) {
    scale = Math.min(DEPTH / section.height, (k ? k.sectionMax : SECTION_MAX_WIDTH) / section.width);
    depth = section.height * scale;
    sectionWidth = section.width * scale;
  }
  const left = k ? Math.max(k.left, sectionWidth + k.sectionMargin) : Math.max(330, sectionWidth + 150);
  const ratioMax = ceilTo(Math.max(limitRatio, 15), 5);
  const stressMax = ceilTo(Math.max(stressTop, fy), 100);
  const mid = top0 + DEPTH / 2;
  const ex = left + (k ? k.ex : 170);
  const sx = ex + (k ? k.sx : 315);
  const gx = sx + (k ? k.gx : 170);
  return {
    scale,
    top: mid - depth / 2,
    mid,
    bot: mid + depth / 2,
    halfDepth: depth / 2,
    cx: left / 2 + (k ? k.cx : 10),
    ex,
    sx,
    gx,
    eu: strainHalf / ratioMax,
    ratioMax,
    su: stressHalf / stressMax,
    stressMax,
    fx: gx + (k ? k.fx : 150),
    strainHalf,
    stressHalf,
    viewW: gx + (k ? 100 : 115) + (withForces ? FORCES_WIDTH : 0),
    viewH: top0 + DEPTH + 95,
  };
}

/** The y of a normalised depth (+1 compression edge at the top, -1 tension edge at the bottom). */
export function depthY(layout: StageLayout, depth: number): number {
  return layout.mid - depth * layout.halfDepth;
}

const fix = (value: number) => Number(value.toFixed(1));

/** One signed part of a profile as a closed polygon against its axis line at `axisX`. */
export function partPath(part: ProfilePart, layout: StageLayout, axisX: number, unit: number): string {
  const first = part.points[0];
  const last = part.points[part.points.length - 1];
  const points = [
    [axisX, depthY(layout, first[1])],
    ...part.points.map(([value, depth]) => [axisX + value * unit, depthY(layout, depth)]),
    [axisX, depthY(layout, last[1])],
  ];
  return `M${points.map(([x, y]) => `${fix(x)} ${fix(y)}`).join("L")}Z`;
}

/** A closed polygon of [value, depth] points, drawn about `axisX`. */
export function polygonPath(points: [number, number][], layout: StageLayout, axisX: number, unit: number): string {
  if (points.length === 0) return "";
  return `M${points.map(([value, depth]) => `${fix(axisX + value * unit)} ${fix(depthY(layout, depth))}`).join("L")}Z`;
}

export type StageShapes = {
  /** the strain block, one polygon per sign: + compression, - tension */
  strain: { sign: 1 | -1; path: string }[];
  /** the stress block */
  stress: { sign: 1 | -1; path: string }[];
  /** the stress above f_y that a flat-yield model leaves out */
  hardened: { sign: 1 | -1; path: string; line: { x: number; y1: number; y2: number } }[];
};

/** The polygons of one frame, from its engine profiles. */
export function frameShapes(
  layout: StageLayout,
  depth: number[],
  strainProfile: number[],
  stressProfile: number[],
  fy: number,
): StageShapes {
  const strain = splitProfile(depth, strainProfile).map((part) => ({
    sign: part.sign,
    path: partPath(part, layout, layout.ex, layout.eu),
  }));
  const stressParts = splitProfile(depth, stressProfile);
  const stress = stressParts.map((part) => ({ sign: part.sign, path: partPath(part, layout, layout.sx, layout.su) }));
  const hardened = stressParts.flatMap((part) => {
    const polygon = hardenedPolygon(part, fy);
    if (polygon.length === 0) return [];
    const ys = polygon.map(([, d]) => depthY(layout, d));
    return [
      {
        sign: part.sign,
        path: polygonPath(polygon, layout, layout.sx, layout.su),
        line: { x: layout.sx + part.sign * fy * layout.su, y1: Math.min(...ys), y2: Math.max(...ys) },
      },
    ];
  });
  return { strain, stress, hardened };
}

/** Round tick values for the stress axis, symmetric about zero: -300 ... 300 for stressMax 300. */
export function stressTicks(stressMax: number): number[] {
  const out: number[] = [];
  for (let v = -stressMax; v <= stressMax; v += 100) out.push(v);
  return out;
}

export function strainTicks(ratioMax: number): number[] {
  const out: number[] = [];
  for (let v = -ratioMax; v <= ratioMax; v += 5) out.push(v);
  return out;
}

/** What lies under the pointer on the depth axis: the fibre and the engine's strain and stress there. */
export type StageProbe = {
  /** the y of the fibre on the drawing */
  y: number;
  /** the normalised depth, +1 at the compression edge and -1 at the tension edge */
  depth: number;
  /** the distance from the neutral axis in mm, + toward the compression edge; null with no section drawn */
  z: number | null;
  /** ε / ε_y and σ [N/mm²] at that fibre, read along the engine's profiles; + compression */
  strainRatio: number;
  stress: number;
  /** σ / f_y */
  stressOverYield: number;
  /** σ / f_u, and σ over the flat-yield (classic) stress at this strain; null where there is none to divide by */
  stressOverUltimate: number | null;
  stressOverClassic: number | null;
};

/**
 * The fibre at drawing height `y`, or null outside the section. The values are interpolated on the
 * engine's own polylines (the same reading the stress arrows use), nothing is calculated here.
 */
export function probeAt(
  layout: StageLayout,
  frame: { depth: number[]; strain_profile: number[]; stress_profile: number[]; neutral_depth?: number },
  fy: number,
  sectionHeight: number | null,
  y: number,
  /** f_u, so the stress can be read as a multiple of it too (0 or left out: not given) */
  fu = 0,
): StageProbe | null {
  if (!(layout.halfDepth > 0) || y < layout.top || y > layout.bot) return null;
  const depth = (layout.mid - y) / layout.halfDepth;
  const stress = profileAt(frame.depth, frame.stress_profile, depth);
  const strainRatio = profileAt(frame.depth, frame.strain_profile, depth);
  // the classic stress at the same strain: elastic up to f_y, then flat
  const classic = Math.min(Math.abs(strainRatio), 1) * fy;
  return {
    y,
    depth,
    z: sectionHeight !== null && sectionHeight > 0 ? (depth - (frame.neutral_depth ?? 0)) * (sectionHeight / 2) : null,
    strainRatio,
    stress,
    stressOverYield: fy > 0 ? stress / fy : 0,
    stressOverUltimate: fu > 0 ? stress / fu : null,
    stressOverClassic: classic > 0 ? Math.abs(stress) / classic : null,
  };
}
