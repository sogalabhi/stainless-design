import { useId, useState, type MouseEvent } from "react";
import type { CombinedResponse } from "../api/types";
import { renderSymbols } from "../components/Symbols";
import { formatFixed } from "../lib/format";
import type { LoadCase, Project } from "../workspace/model";
import { useCase } from "../workspace/useCase";
import { niceCeil, path } from "./chart";
import { scales, ticksIn, useChartZoom, ZoomBox, ZoomTools } from "./zoom";
import { interactionOf, nearestPoint, underCurve, type Panel } from "./interaction";
import { svgSymbols } from "./svgText";

const W = 440;
const H = 360;
const M = { left: 62, right: 18, top: 18, bottom: 48 };

type Hover = { panel: Panel["key"]; curve: string; x: number; y: number };

function PanelChart({ panel, satisfied, hover, onHover }: { panel: Panel; satisfied: boolean; hover: Hover | null; onHover: (h: Hover | null) => void }) {
  const xs = panel.curves.flatMap((c) => c.points.map((p) => p[0]));
  const ys = panel.curves.flatMap((c) => c.points.map((p) => p[1]));
  const xMax = niceCeil(Math.max(...xs, panel.point.x * 1.05), 5);
  const yMax = niceCeil(Math.max(...ys, panel.point.y * 1.05), 5);
  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;
  const plot = { left: M.left, top: M.top, width: iw, height: ih };
  const zoom = useChartZoom({ kind: "axes", full: { x0: 0, x1: xMax, y0: 0, y1: yMax }, plot, width: W, height: H });
  const clip = `clip-${useId().replace(/:/g, "")}`;
  const { domain } = zoom;
  const { sx, sy } = scales(domain, plot);
  const inside = panel.carries ? satisfied : underCurve(panel);
  const px = sx(panel.point.x);
  const py = sy(panel.point.y);
  const flip = px > W - 150;
  const mine = hover?.panel === panel.key ? hover : null;

  const move = (e: MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const k = rect.width > 0 ? W / rect.width : 1;
    const x = ((e.clientX - rect.left) * k - M.left) / iw;
    const y = 1 - ((e.clientY - rect.top) * k - M.top) / ih;
    const spanX = domain.x1 - domain.x0;
    const spanY = domain.y1 - domain.y0;
    const near = nearestPoint(panel, [domain.x0 + x * spanX, domain.y0 + y * spanY], spanX, spanY);
    onHover(near ? { panel: panel.key, curve: near.curve.label, x: near.point[0], y: near.point[1] } : null);
  };

  return (
    <figure className="ix-panel">
      <figcaption>
        <span>{renderSymbols(panel.title)}</span>
        <ZoomTools zoom={zoom} />
      </figcaption>
      <svg
        ref={zoom.svg}
        {...zoom.handlers}
        className={`chart ix-chart zoomable ${zoom.mode}`}
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`${panel.title}: the curve of the standard and the design point, ${inside ? "inside" : "outside"}`}
        onMouseMove={move}
        onMouseLeave={() => onHover(null)}
      >
        <defs>
          <clipPath id={clip}>
            <rect x={M.left} y={M.top} width={iw} height={ih} />
          </clipPath>
        </defs>
        {ticksIn(domain.y0, domain.y1, 5).map((v) => (
          <g key={`y${v}`}>
            <path className="grid" d={`M${M.left} ${sy(v)}H${W - M.right}`} />
            <text x={M.left - 8} y={sy(v) + 4} textAnchor="end" className="num">{v}</text>
          </g>
        ))}
        <path className="axis" d={`M${M.left} ${M.top}V${M.top + ih}H${W - M.right}`} />
        {ticksIn(domain.x0, domain.x1, 5).map((v) => (
          <g key={`x${v}`}>
            <path className="tick" d={`M${sx(v)} ${M.top + ih}v5`} />
            <text x={sx(v)} y={M.top + ih + 19} textAnchor="middle" className="num">{v}</text>
          </g>
        ))}
        <text x={M.left + iw / 2} y={H - 8} textAnchor="middle" className="axis-title">{svgSymbols(panel.xLabel)}</text>
        <text transform={`translate(15 ${M.top + ih / 2}) rotate(-90)`} textAnchor="middle" className="axis-title">{svgSymbols(panel.yLabel)}</text>

        <g clipPath={`url(#${clip})`}>
        {panel.curves.map((c) => (
          <path key={c.key} className={c.used ? "curve" : "classic"} d={path(c.points, sx, sy)} />
        ))}
        {mine ? <rect x={sx(mine.x) - 4} y={sy(mine.y) - 4} width={8} height={8} className="ix-hover" /> : null}
        <rect x={px - 6} y={py - 6} width={12} height={12} className={`ix-dot ${inside ? "ok" : "bad"}`} data-testid={`design-point-${panel.key}`} data-inside={inside ? "true" : "false"} />
        <text x={px + (flip ? -12 : 12)} y={py - 12} textAnchor={flip ? "end" : "start"} className="label dot-label">
          design point, {inside ? "inside" : "outside"}
        </text>
        </g>
        {panel.curves.length > 1
          ? panel.curves.map((c, i) => (
              <text key={c.key} x={W - M.right - 6} y={M.top + 16 + i * 18} textAnchor="end" className={`label${c.used ? "" : " muted"}`}>
                {c.label}{c.used ? ", used" : ""}
              </text>
            ))
          : null}
        {panel.curves.length === 1 ? (
          <text x={W - M.right - 6} y={M.top + 16} textAnchor="end" className="label">{panel.curves[0].label}</text>
        ) : null}
        <ZoomBox zoom={zoom} />
      </svg>
    </figure>
  );
}

function SumChart({ parts, total, satisfied }: { parts: { label: string; value: number }[]; total: number | null; satisfied: boolean }) {
  const top = Math.max(1, total ?? 0) * 1.1;
  const iw = 900;
  const x = (v: number) => 24 + (v / top) * iw;
  let at = 0;
  const shades = ["var(--color-neutral-800)", "var(--color-neutral-500)", "var(--color-neutral-300)"];
  return (
    <div className="ix-sum">
      <svg className="chart" viewBox="0 0 960 150" role="img" aria-label="The ratios of the linear sum, added up against the limit of 1">
        {parts.map((p, i) => {
          const x0 = x(at);
          at += p.value;
          return <rect key={p.label} x={x0} y={44} width={x(at) - x0} height={34} fill={shades[i % shades.length]} />;
        })}
        <path className="limit" d={`M${x(1)} 30V96`} />
        <text x={x(1)} y={22} textAnchor="middle" className="num">limit 1</text>
        <path className="axis" d={`M${x(0)} 96H${x(top)}`} />
        <rect x={x(total ?? at) - 6} y={106} width={12} height={12} className={`ix-dot ${satisfied ? "ok" : "bad"}`} data-testid="design-point-sum" data-inside={satisfied ? "true" : "false"} />
        <text x={x(total ?? at) - 12} y={134} textAnchor="end" className="label dot-label">sum = {formatFixed(total ?? at, 3)}, {satisfied ? "inside" : "outside"}</text>
      </svg>
      <ul className="ix-legend">
        {parts.map((p, i) => (
          <li key={p.label}>
            <span className="ix-swatch" style={{ background: shades[i % shades.length] }} aria-hidden="true" />
            {renderSymbols(p.label)} = {formatFixed(p.value, 3)}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** The interaction curves of B.6.4 with the design point, in kN and kN·m. Every curve is the engine's. */
export function InteractionView({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { status, data } = useCase(project, loadCase);
  const [hover, setHover] = useState<Hover | null>(null);
  if (!data) {
    return <p className="canvas-note">{status.message ?? "The curves appear when the combined load case is calculated: give N_Ed, the moments and the section."}</p>;
  }
  const d = data as CombinedResponse;
  const shape = interactionOf(d);
  const last = d.trace.length > 0 ? d.trace[d.trace.length - 1] : null;
  const hoveredPanel = shape.kind === "panels" && hover ? shape.panels.find((p) => p.key === hover.panel) : undefined;
  const readout = hover && hoveredPanel ? `${hover.curve}: ${hoveredPanel.xName} = ${Number(hover.x.toPrecision(3))} ${hoveredPanel.xName === "N" ? "kN" : "kN·m"}, ${hoveredPanel.yName} = ${Number(hover.y.toPrecision(3))} kN·m` : null;
  return (
    <div className="chart-view interaction-view">
      <div className="chart-tools">
        <span className="chart-title">Criterion {d.formula_label}</span>
        <span className={`ix-verdict ${d.satisfied ? "ok" : "bad"}`}>
          <strong>{d.satisfied ? "Satisfied" : "Not satisfied"}</strong>
          {d.criterion !== null && d.criterion !== undefined ? <>, criterion {Number(d.criterion.toPrecision(3))} (limit 1)</> : null}
        </span>
      </div>
      {shape.kind === "panels" ? (
        <div className="ix-panels">
          {shape.panels.map((p) => (
            <PanelChart key={p.key} panel={p} satisfied={d.satisfied} hover={hover} onHover={setHover} />
          ))}
        </div>
      ) : null}
      {shape.kind === "sum" ? (
        <>
          <SumChart parts={shape.parts} total={shape.total} satisfied={d.satisfied} />
          <p className="branch">{d.formula_label} is a linear sum with no gain, so the engine returns no curve; the ratios are added up here.</p>
        </>
      ) : null}
      {shape.kind === "none" ? <p className="canvas-note">{renderSymbols(shape.reason)}</p> : null}
      <p className="ix-readout" aria-live="polite">{readout ?? (shape.kind === "panels" ? "Hover a curve to read a point." : " ")}</p>
      <div className="ix-formula">
        <span>Formula used, {d.formula_label}:</span>{" "}
        {last ? <span className="sym">{renderSymbols(last.formula && last.formula !== "input" ? last.formula : last.symbol)}</span> : null}
      </div>
      <p className="branch">{d.verdict_label}</p>
    </div>
  );
}
