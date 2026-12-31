/**
 * The geometry of the Help sketch of local buckling: a short square hollow section in axial compression,
 * drawn in isometric projection, with its walls wrinkled the way plate buckling wrinkles them. A
 * picture of the mechanics, not a calculation (no value here reaches the engine or a result):
 *
 * - across each wall the deflection is one half sine wave, zero at the corners: the corners are the
 *   held edges of the plates, so they stay straight and the member axis stays straight;
 * - along the member the deflection is `waves` half sine waves, each about as long as the wall is wide
 *   (the half-wavelength of a long plate held on both long edges is close to its width b);
 * - neighbouring walls deflect in opposite senses (one out, the next in), so the right angle at each
 *   corner is kept; the loaded ends are held, so the deflection is zero there.
 *
 * Coordinates: u and v across the section (0 to b), s along the member (0 at the bottom, L at the top).
 * The screen has x to the right and y down (SVG).
 */

export type LocalBucklingSketch = {
  /** the side b of the square section and the length L, in drawing units */
  b: number;
  length: number;
  /** the number of half waves along the length */
  waves: number;
  /** the largest wall deflection, in drawing units */
  amplitude: number;
  /** the screen point of u = v = s = 0 */
  origin: [number, number];
};

export type Pt = [number, number];

const COS30 = Math.cos(Math.PI / 6);

/** Isometric projection: a point (u, v, s) of the stub to the screen. */
export function project(sketch: LocalBucklingSketch, u: number, v: number, s: number): Pt {
  const [ox, oy] = sketch.origin;
  return [ox + (u - v) * COS30, oy - s + (u + v) * 0.5];
}

/** The out-of-plane deflection of the wall at u = b (sign +: outward) at v across it and s along. */
export function wallDeflection(sketch: LocalBucklingSketch, across: number, s: number): number {
  const { b, length, waves, amplitude } = sketch;
  return amplitude * Math.sin((Math.PI * across) / b) * Math.sin((Math.PI * waves * s) / length);
}

/**
 * A point on one of the two walls seen in the drawing: wall "A" is u = b (deflects along +u, outward),
 * wall "B" is v = b (deflects along -v, inward where A goes outward). `across` runs 0 to b over the wall.
 */
export function wallPoint(sketch: LocalBucklingSketch, wall: "A" | "B", across: number, s: number): Pt {
  const w = wallDeflection(sketch, across, s);
  return wall === "A" ? project(sketch, sketch.b + w, across, s) : project(sketch, across, sketch.b - w, s);
}

function path(points: Pt[]): string {
  return points.map(([x, y], i) => `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
}

/** A line along the member on a wall, at `across` (0 to b), as SVG path data. */
export function alongLine(sketch: LocalBucklingSketch, wall: "A" | "B", across: number, steps = 48): string {
  const points: Pt[] = [];
  for (let i = 0; i <= steps; i += 1) points.push(wallPoint(sketch, wall, across, (sketch.length * i) / steps));
  return path(points);
}

/** A line across a wall at the height s, as SVG path data: the half sine across the width shows. */
export function acrossLine(sketch: LocalBucklingSketch, wall: "A" | "B", s: number, steps = 16): string {
  const points: Pt[] = [];
  for (let i = 0; i <= steps; i += 1) points.push(wallPoint(sketch, wall, (sketch.b * i) / steps, s));
  return path(points);
}

/**
 * The half-wave cells of a wall between two nodes (where the deflection is zero all across the wall),
 * as polygons of four screen points, each with the sense it deflects in: +1 outward, -1 inward. The
 * node lines and the corners do not move, so the cells are the flat wall's own panels.
 */
export function wallCells(sketch: LocalBucklingSketch, wall: "A" | "B"): { points: Pt[]; sense: 1 | -1 }[] {
  const { b, length, waves } = sketch;
  const at = (across: number, s: number) => (wall === "A" ? project(sketch, b, across, s) : project(sketch, across, b, s));
  return Array.from({ length: waves }, (_, k) => {
    const s0 = (k * length) / waves;
    const s1 = ((k + 1) * length) / waves;
    const outward = Math.sin((Math.PI * waves * (s0 + s1)) / (2 * length)) > 0;
    // wall A goes out where the deflection is positive, wall B (the next wall round) goes in there
    const sense: 1 | -1 = outward === (wall === "A") ? 1 : -1;
    return { points: [at(0, s0), at(b, s0), at(b, s1), at(0, s1)], sense };
  });
}

/** The heights of the crests (largest deflection) along the member: the middle of each half wave. */
export function crests(sketch: LocalBucklingSketch): number[] {
  return Array.from({ length: sketch.waves }, (_, k) => ((k + 0.5) * sketch.length) / sketch.waves);
}

/**
 * The outline of the section at a crest, in plan, centred on (cx, cy): the square of side `side`, each
 * wall bowed by `bow` as a half sine (the walls facing left and right outward, the other two inward),
 * as SVG path data. The corners stay where they are.
 */
export function crestOutline(cx: number, cy: number, side: number, bow: number, steps = 12): string {
  const h = side / 2;
  const points: Pt[] = [];
  // corners in order, and the outward normal of the wall that starts at each one; sign +1 out, -1 in
  const walls: { from: Pt; to: Pt; normal: Pt; sign: number }[] = [
    { from: [-h, -h], to: [h, -h], normal: [0, -1], sign: -1 },
    { from: [h, -h], to: [h, h], normal: [1, 0], sign: 1 },
    { from: [h, h], to: [-h, h], normal: [0, 1], sign: -1 },
    { from: [-h, h], to: [-h, -h], normal: [-1, 0], sign: 1 },
  ];
  for (const { from, to, normal, sign } of walls) {
    for (let i = 0; i < steps; i += 1) {
      const t = i / steps;
      const w = sign * bow * Math.sin(Math.PI * t);
      points.push([cx + from[0] + (to[0] - from[0]) * t + normal[0] * w, cy + from[1] + (to[1] - from[1]) * t + normal[1] * w]);
    }
  }
  return `${path(points)} Z`;
}

/** Points of a half sine bow between (x, y0) and (x, y1), bulging by `amplitude` in x: a pinned column. */
export function halfSineBow(x: number, y0: number, y1: number, amplitude: number, steps = 32): string {
  const points: Pt[] = [];
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    points.push([x + amplitude * Math.sin(Math.PI * t), y0 + (y1 - y0) * t]);
  }
  return path(points);
}
