import { useCallback, useRef, useState, type PointerEvent, type RefObject } from "react";

/**
 * Hover for the two line charts. The pointer's place in the plot is turned into a value on the x axis; the chart
 * reads its curves at that value (from the engine's points, never computed here) and draws a crosshair and a readout.
 * The readout is also kept as text under the chart for screen readers and for touch (a tap moves it).
 * `xMin` and `xMax` are the x range shown (it changes with the zoom); `svg` may be shared with the zoom.
 */
export function useChartHover(opts: {
  width: number;
  height: number;
  left: number;
  right: number;
  xMax: number;
  xMin?: number;
  svg?: RefObject<SVGSVGElement | null>;
}): {
  svg: RefObject<SVGSVGElement | null>;
  x: number | null;
  handlers: { onPointerMove: (e: PointerEvent<SVGSVGElement>) => void; onPointerDown: (e: PointerEvent<SVGSVGElement>) => void; onPointerLeave: () => void };
} {
  const { width, left, right, xMax } = opts;
  const xMin = opts.xMin ?? 0;
  const own = useRef<SVGSVGElement | null>(null);
  const svg = opts.svg ?? own;
  const [x, setX] = useState<number | null>(null);
  const move = useCallback(
    (e: PointerEvent<SVGSVGElement>) => {
      const el = svg.current;
      if (!el) return;
      // the svg keeps its aspect ratio and is centred in its box (side margins when the box is wider): the
      // screen matrix maps the pointer into the viewBox exactly; jsdom has none, so the box is the fallback
      const matrix = el.getScreenCTM?.();
      let vx: number;
      if (matrix && el.createSVGPoint) {
        const p = el.createSVGPoint();
        p.x = e.clientX;
        p.y = e.clientY;
        vx = p.matrixTransform(matrix.inverse()).x;
      } else {
        const box = el.getBoundingClientRect();
        if (box.width === 0) return;
        vx = ((e.clientX - box.left) / box.width) * width;
      }
      const frac = (vx - left) / (width - left - right);
      setX(frac < 0 || frac > 1 ? null : xMin + frac * (xMax - xMin));
    },
    [svg, width, left, right, xMin, xMax],
  );
  return { svg, x, handlers: { onPointerMove: move, onPointerDown: move, onPointerLeave: () => setX(null) } };
}

type Handlers = Partial<Record<"onPointerDown" | "onPointerMove" | "onPointerUp" | "onPointerCancel" | "onPointerLeave" | "onDoubleClick", (e: never) => void>>;

/** Two sets of svg event handlers as one: each event calls both. */
export function both<A extends Handlers, B extends Handlers>(a: A, b: B): A & B {
  const out: Record<string, (e: never) => void> = { ...a, ...b };
  for (const key of Object.keys(a) as (keyof Handlers)[]) {
    const fa = a[key];
    const fb = b[key];
    if (fa && fb) out[key] = (e: never) => {
      fa(e);
      fb(e);
    };
  }
  return out as A & B;
}
