import { useCallback, useRef, useState, type PointerEvent, type RefObject } from "react";

/**
 * Hover for the two line charts. The pointer's place in the plot is turned into a value on the x axis; the chart
 * reads its curves at that value (from the engine's points, never computed here) and draws a crosshair and a readout.
 * The readout is also kept as text under the chart for screen readers and for touch (a tap moves it).
 */
export function useChartHover(opts: { width: number; height: number; left: number; right: number; xMax: number }): {
  svg: RefObject<SVGSVGElement | null>;
  x: number | null;
  handlers: { onPointerMove: (e: PointerEvent<SVGSVGElement>) => void; onPointerDown: (e: PointerEvent<SVGSVGElement>) => void; onPointerLeave: () => void };
} {
  const { width, left, right, xMax } = opts;
  const svg = useRef<SVGSVGElement | null>(null);
  const [x, setX] = useState<number | null>(null);
  const move = useCallback(
    (e: PointerEvent<SVGSVGElement>) => {
      const el = svg.current;
      if (!el) return;
      const box = el.getBoundingClientRect();
      if (box.width === 0) return;
      // the svg keeps its aspect ratio, so one scale serves both axes
      const vx = ((e.clientX - box.left) / box.width) * width;
      const frac = (vx - left) / (width - left - right);
      setX(frac < 0 || frac > 1 ? null : frac * xMax);
    },
    [width, left, right, xMax],
  );
  return { svg, x, handlers: { onPointerMove: move, onPointerDown: move, onPointerLeave: () => setX(null) } };
}
