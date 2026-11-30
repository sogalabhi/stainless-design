/** Helpers for the two line charts (material and slenderness): they arrange the engine's points, they never compute a resistance. */

export type Pt = [number, number];

/** The first trace of a Plotly figure whose name starts with `prefix`, as points. */
export function tracePoints(figure: Record<string, unknown>, prefix: string): Pt[] {
  const data = (figure.data as { name?: string | null; x?: number[]; y?: number[] }[] | undefined) ?? [];
  const trace = data.find((t) => typeof t.name === "string" && t.name.startsWith(prefix));
  if (!trace?.x || !trace.y) return [];
  return trace.x.map((x, i): Pt => [x, trace.y![i]]);
}

/** The y of a polyline at x (the engine's points, read between two of them). Clamped to the ends. */
export function yAt(points: Pt[], x: number): number {
  if (points.length === 0) return 0;
  if (x <= points[0][0]) return points[0][1];
  for (let i = 1; i < points.length; i += 1) {
    if (x <= points[i][0]) {
      const span = points[i][0] - points[i - 1][0];
      return span === 0 ? points[i][1] : points[i - 1][1] + ((points[i][1] - points[i - 1][1]) * (x - points[i - 1][0])) / span;
    }
  }
  return points[points.length - 1][1];
}

/** The x of a rising polyline at height y: where the curve has this stress. */
export function xAtY(points: Pt[], y: number): number {
  if (points.length === 0) return 0;
  if (y <= points[0][1]) return points[0][0];
  for (let i = 1; i < points.length; i += 1) {
    if (y <= points[i][1]) {
      const span = points[i][1] - points[i - 1][1];
      return span === 0 ? points[i][0] : points[i - 1][0] + ((points[i][0] - points[i - 1][0]) * (y - points[i - 1][1])) / span;
    }
  }
  return points[points.length - 1][0];
}

/** The part of a polyline between x0 and x1, with the end points read on the line. */
export function clipX(points: Pt[], x0: number, x1: number): Pt[] {
  const inside = points.filter(([x]) => x > x0 && x < x1);
  return [[x0, yAt(points, x0)], ...inside, [x1, yAt(points, x1)]];
}

/** Round tick values from 0 up to `max`: a step of 1, 2, 5 or 10 times a power of ten, about `count` ticks. */
export function niceTicks(max: number, count = 5): number[] {
  if (!(max > 0)) return [0];
  const raw = max / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw) ?? 10 * power;
  const out: number[] = [];
  for (let v = 0; v <= max + step * 1e-9; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}

export function niceCeil(value: number, count = 5): number {
  const ticks = niceTicks(value, count);
  const last = ticks[ticks.length - 1];
  if (last >= value) return last;
  const step = ticks.length > 1 ? ticks[1] - ticks[0] : 1;
  return last + step;
}

/** The engine writes subscripts as HTML (<sub>y</sub>); the drawings write them as ε_y. */
export function plainSymbols(text: string): string {
  return text.replace(/<sub>(.*?)<\/sub>/g, "_$1").replace(/<[^>]+>/g, "");
}

export function path(points: Pt[], x: (v: number) => number, y: (v: number) => number): string {
  return points.map(([px, py], i) => `${i === 0 ? "M" : "L"}${x(px).toFixed(1)} ${y(py).toFixed(1)}`).join("");
}
