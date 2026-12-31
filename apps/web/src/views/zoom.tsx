import { useRef, useState, type MouseEvent, type PointerEvent, type RefObject } from "react";

/**
 * Zoom for the drawings, as the old Plotly charts had it: drag a box to zoom, a Pan mode, zoom in and out by a
 * step, and Reset (also a double click). The wheel is left to scroll the page.
 *
 * Two kinds:
 * - "axes": a chart. The domain is a range of values on each axis (y up); the chart redraws its axes for it, so the
 *   ticks follow the zoom. A wide flat drag zooms x only, a tall thin one y only.
 * - "view": a drawing. The domain is the svg viewBox (y down); the picture is magnified and keeps its proportions.
 *
 * Nothing here reads or changes a value of the engine: only which part of the drawing is shown.
 */

export type Domain = { x0: number; x1: number; y0: number; y1: number };
/** A rectangle in svg user units. */
export type Box = { left: number; top: number; width: number; height: number };

type Options =
  | { kind: "axes"; full: Domain; plot: Box; width: number; height: number }
  | { kind: "view"; full: Domain };

export type Zoom = {
  domain: Domain;
  zoomed: boolean;
  mode: "zoom" | "pan";
  setMode: (mode: "zoom" | "pan") => void;
  zoomBy: (factor: number) => void;
  reset: () => void;
  /** the box being dragged, in svg user units of the current view */
  box: Box | null;
  /** the viewBox to draw: the domain for a drawing, the whole svg for a chart */
  viewBox: string;
  svg: RefObject<SVGSVGElement | null>;
  handlers: {
    onPointerDown: (e: PointerEvent<SVGSVGElement>) => void;
    onPointerMove: (e: PointerEvent<SVGSVGElement>) => void;
    onPointerUp: (e: PointerEvent<SVGSVGElement>) => void;
    onPointerCancel: () => void;
    onDoubleClick: (e: MouseEvent<SVGSVGElement>) => void;
  };
};

/** Below this drag (svg units) a press is a click, not a box. */
const MIN_DRAG = 8;
/** The deepest zoom, as a share of the full span. */
const MIN_SHARE = 1e-3;

function sameDomain(a: Domain, b: Domain): boolean {
  return a.x0 === b.x0 && a.x1 === b.x1 && a.y0 === b.y0 && a.y1 === b.y1;
}

/** The point of the pointer in svg user units (of the viewBox the svg has now). */
function userPoint(svg: SVGSVGElement, clientX: number, clientY: number, view: Box): [number, number] {
  const matrix = svg.getScreenCTM?.();
  if (matrix && svg.createSVGPoint) {
    const p = svg.createSVGPoint();
    p.x = clientX;
    p.y = clientY;
    const q = p.matrixTransform(matrix.inverse());
    return [q.x, q.y];
  }
  const rect = svg.getBoundingClientRect();
  const fx = rect.width > 0 ? (clientX - rect.left) / rect.width : 0;
  const fy = rect.height > 0 ? (clientY - rect.top) / rect.height : 0;
  return [view.left + fx * view.width, view.top + fy * view.height];
}

/** Svg user units per screen pixel, the same on both axes (the svg keeps its proportions). */
function unitsPerPixel(svg: SVGSVGElement, view: Box): number {
  const rect = svg.getBoundingClientRect();
  if (!(rect.width > 0) || !(rect.height > 0)) return 1;
  return Math.max(view.width / rect.width, view.height / rect.height);
}

export function useChartZoom(options: Options): Zoom {
  const full = options.full;
  const svg = useRef<SVGSVGElement | null>(null);
  // the zoom belongs to the full domain it was made on: new inputs (a new full domain) show the whole drawing again
  const [state, setState] = useState<{ full: Domain; domain: Domain } | null>(null);
  const [mode, setMode] = useState<"zoom" | "pan">("zoom");
  const [box, setBox] = useState<Box | null>(null);
  const drag = useRef<{ start: [number, number]; client: [number, number]; domain: Domain } | null>(null);

  const domain = state && sameDomain(state.full, full) ? state.domain : full;
  const zoomed = !sameDomain(domain, full);
  const view: Box =
    options.kind === "view"
      ? { left: domain.x0, top: domain.y0, width: domain.x1 - domain.x0, height: domain.y1 - domain.y0 }
      : { left: 0, top: 0, width: options.width, height: options.height };

  const set = (next: Domain) => {
    const minX = (full.x1 - full.x0) * MIN_SHARE;
    const minY = (full.y1 - full.y0) * MIN_SHARE;
    if (next.x1 - next.x0 < minX || next.y1 - next.y0 < minY) return;
    setState({ full, domain: next });
  };
  const reset = () => setState(null);
  const zoomBy = (factor: number) => {
    const cx = (domain.x0 + domain.x1) / 2;
    const cy = (domain.y0 + domain.y1) / 2;
    const hx = ((domain.x1 - domain.x0) / 2) * factor;
    const hy = ((domain.y1 - domain.y0) / 2) * factor;
    // zooming out no further than the whole drawing
    if (factor > 1 && 2 * hx >= full.x1 - full.x0 && 2 * hy >= full.y1 - full.y0) return reset();
    set({ x0: cx - hx, x1: cx + hx, y0: cy - hy, y1: cy + hy });
  };

  /** A rectangle in svg units turned into a domain. */
  const boxDomain = (b: Box): Domain => {
    if (options.kind === "view") {
      // keep the proportions of the drawing: the box grows in its short direction, about its centre
      const aspect = (full.x1 - full.x0) / (full.y1 - full.y0);
      let { width, height } = b;
      if (width / height > aspect) height = width / aspect;
      else width = height * aspect;
      const cx = b.left + b.width / 2;
      const cy = b.top + b.height / 2;
      return { x0: cx - width / 2, x1: cx + width / 2, y0: cy - height / 2, y1: cy + height / 2 };
    }
    const { plot } = options;
    const xOf = (u: number) => domain.x0 + ((u - plot.left) / plot.width) * (domain.x1 - domain.x0);
    const yOf = (v: number) => domain.y0 + ((plot.top + plot.height - v) / plot.height) * (domain.y1 - domain.y0);
    const wide = b.width >= MIN_DRAG;
    const tall = b.height >= MIN_DRAG;
    return {
      x0: wide ? xOf(b.left) : domain.x0,
      x1: wide ? xOf(b.left + b.width) : domain.x1,
      y0: tall ? yOf(b.top + b.height) : domain.y0,
      y1: tall ? yOf(b.top) : domain.y1,
    };
  };

  const clampToPlot = ([u, v]: [number, number]): [number, number] => {
    if (options.kind === "view") return [u, v];
    const { plot } = options;
    return [Math.min(plot.left + plot.width, Math.max(plot.left, u)), Math.min(plot.top + plot.height, Math.max(plot.top, v))];
  };

  const onPointerDown = (e: PointerEvent<SVGSVGElement>) => {
    // a finger scrolls the page; zoom on a phone is the + and − buttons
    if (e.pointerType === "touch" || e.button !== 0 || !svg.current) return;
    const p = userPoint(svg.current, e.clientX, e.clientY, view);
    if (options.kind === "axes") {
      const { plot } = options;
      if (p[0] < plot.left || p[0] > plot.left + plot.width || p[1] < plot.top || p[1] > plot.top + plot.height) return;
    }
    drag.current = { start: p, client: [e.clientX, e.clientY], domain };
    e.currentTarget.setPointerCapture?.(e.pointerId);
  };

  const onPointerMove = (e: PointerEvent<SVGSVGElement>) => {
    const d = drag.current;
    if (!d || !svg.current) return;
    if (mode === "pan") {
      const k = unitsPerPixel(svg.current, view);
      const du = (e.clientX - d.client[0]) * k;
      const dv = (e.clientY - d.client[1]) * k;
      const s = d.domain;
      if (options.kind === "view") {
        // the viewBox moves with the pointer, so the units per pixel are those of the domain at the start
        setState({ full, domain: { x0: s.x0 - du, x1: s.x1 - du, y0: s.y0 - dv, y1: s.y1 - dv } });
      } else {
        const { plot } = options;
        const ax = (du / plot.width) * (s.x1 - s.x0);
        const ay = (dv / plot.height) * (s.y1 - s.y0);
        setState({ full, domain: { x0: s.x0 - ax, x1: s.x1 - ax, y0: s.y0 + ay, y1: s.y1 + ay } });
      }
      return;
    }
    const [u, v] = clampToPlot(userPoint(svg.current, e.clientX, e.clientY, view));
    const [u0, v0] = d.start;
    setBox({ left: Math.min(u, u0), top: Math.min(v, v0), width: Math.abs(u - u0), height: Math.abs(v - v0) });
  };

  const onPointerUp = (e: PointerEvent<SVGSVGElement>) => {
    const d = drag.current;
    drag.current = null;
    e.currentTarget.releasePointerCapture?.(e.pointerId);
    if (!d || mode === "pan" || !box) return setBox(null);
    const big = options.kind === "view" ? box.width >= MIN_DRAG * (view.width / full.x1) && box.height >= MIN_DRAG * (view.height / full.y1) : box.width >= MIN_DRAG || box.height >= MIN_DRAG;
    if (big) set(boxDomain(box));
    setBox(null);
  };

  return {
    domain,
    zoomed,
    mode,
    setMode,
    zoomBy,
    reset,
    box,
    viewBox: `${view.left} ${view.top} ${view.width} ${view.height}`,
    svg,
    handlers: {
      onPointerDown,
      onPointerMove,
      onPointerUp,
      onPointerCancel: () => {
        drag.current = null;
        setBox(null);
      },
      onDoubleClick: () => reset(),
    },
  };
}

/** Round tick values inside [lo, hi]: a step of 1, 2, 5 or 10 times a power of ten, about `count` ticks. */
export function ticksIn(lo: number, hi: number, count = 5): number[] {
  const span = hi - lo;
  if (!(span > 0)) return [lo];
  const raw = span / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw) ?? 10 * power;
  const out: number[] = [];
  for (let i = Math.ceil(lo / step - 1e-9); i * step <= hi + step * 1e-9; i += 1) out.push(Number((i * step).toPrecision(12)));
  return out;
}

/** The scales of a chart's plot for the shown domain: value to svg units. */
export function scales(domain: Domain, plot: Box): { sx: (v: number) => number; sy: (v: number) => number } {
  return {
    sx: (v) => plot.left + ((v - domain.x0) / (domain.x1 - domain.x0)) * plot.width,
    sy: (v) => plot.top + plot.height - ((v - domain.y0) / (domain.y1 - domain.y0)) * plot.height,
  };
}

/** The selection box while a zoom box is dragged. */
export function ZoomBox({ zoom }: { zoom: Zoom }) {
  const b = zoom.box;
  return b ? <rect className="zoom-box" x={b.left} y={b.top} width={b.width} height={b.height} pointerEvents="none" /> : null;
}

/** The zoom buttons over a drawing. */
export function ZoomTools({ zoom, what = "chart" }: { zoom: Zoom; what?: string }) {
  return (
    <div className="zoom-tools" role="group" aria-label={`Zoom the ${what}`}>
      <div className="segmented">
        <button type="button" aria-pressed={zoom.mode === "zoom"} onClick={() => zoom.setMode("zoom")} title={`Drag a box over the ${what} to zoom into it`}>
          Zoom
        </button>
        <button type="button" aria-pressed={zoom.mode === "pan"} onClick={() => zoom.setMode("pan")} title={`Drag to move the ${what}`}>
          Pan
        </button>
      </div>
      <div className="segmented">
        <button type="button" onClick={() => zoom.zoomBy(0.5)} aria-label="Zoom in">+</button>
        <button type="button" onClick={() => zoom.zoomBy(2)} aria-label="Zoom out">−</button>
      </div>
      <button type="button" className="zoom-reset" onClick={zoom.reset} disabled={!zoom.zoomed} title="Show the whole drawing again (or double-click it)">
        Reset
      </button>
    </div>
  );
}
