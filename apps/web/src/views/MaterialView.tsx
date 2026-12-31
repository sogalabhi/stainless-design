import { useId, useState } from "react";
import { formatFixed, formatRatio } from "../lib/format";
import type { MaterialModelResponse } from "../api/types";
import type { LoadCase, Project } from "../workspace/model";
import { useMaterialModel } from "../workspace/queries";
import { clipX, niceCeil, path, plainSymbols, tracePoints, xAtY, yAt, type Pt } from "./chart";
import { svgSymbols } from "./svgText";
import { both, useChartHover } from "./hover";
import { scales, ticksIn, useChartZoom, ZoomBox, ZoomTools } from "./zoom";
import { renderSymbols } from "../components/Symbols";
import { useStore } from "../workspace/store";
import { useStageData } from "./useStageData";

const W = 960;
const H = 440;
const M_FULL = { left: 64, right: 190, top: 20, bottom: 50 };
const M_COMPACT = { left: 64, right: 24, top: 20, bottom: 50 };

type Mark = { x: number; y: number; text: string };

function marksOf(figure: Record<string, unknown>): Mark[] {
  const data = (figure.data as { name?: string | null; mode?: string; x?: number[]; y?: number[]; text?: string[] | string }[] | undefined) ?? [];
  return data
    .filter((t) => !t.name && t.mode?.includes("text") && t.x && t.y && t.text)
    .map((t) => ({ x: t.x![0], y: t.y![0], text: plainSymbols(Array.isArray(t.text) ? t.text[0] : (t.text as string)) }));
}

type Marker = { stress: number; ratio: number };

/**
 * The drawing alone: the engine's B.4 curve against the traditional flat line, the gap hatched up to the strain limit,
 * and the point the slider stands on. It reads only what it is given, so the home page draws the same figure.
 */
export function MaterialChart({ answer, schematic, limit, now, lightStrain = false, lightStress = false, label, compact = false, zoomable = false }: {
  answer: MaterialModelResponse;
  schematic: boolean;
  /** the strain limit of a section: its stress and strain as a multiple of first yield */
  limit: Marker | null;
  /** the slider's point */
  now: Marker | null;
  lightStrain?: boolean;
  lightStress?: boolean;
  label?: string;
  /** labels of the two lines sit inside the plot, for a narrow figure */
  compact?: boolean;
  /** drag to zoom, with the zoom buttons above */
  zoomable?: boolean;
}) {
  const M = compact ? M_COMPACT : M_FULL;
  const hatch = useId().replace(/:/g, "");
  const clip = `clip-${hatch}`;
  const ey = answer.values.yield_strain;
  const fy = answer.material.fy;
  // true scale plots strain itself; the axis here is in multiples of first yield, the one scaling of the engine's x
  const toRatio = (x: number) => (schematic ? x : x / ey);
  const csm: Pt[] = tracePoints(answer.figure, "CSM bilinear").map(([x, y]) => [toRatio(x), y]);
  const classic: Pt[] = tracePoints(answer.figure, "Elastic-perfectly").map(([x, y]) => [toRatio(x), y]);
  const keyMarks = marksOf(answer.figure).map((m) => ({ ...m, x: toRatio(m.x) }));

  const limitStress = limit ? Math.abs(limit.stress) : null;
  const limitX = limitStress === null ? null : xAtY(csm, limitStress);
  const nowStress = now ? Math.abs(now.stress) : null;
  const nowX = nowStress === null ? null : xAtY(csm, nowStress);

  const fullX = csm.length ? csm[csm.length - 1][0] : 1;
  const xMax = schematic || limitX === null ? fullX : niceCeil(Math.max(limitX * 1.2, 1), 6);
  const csmShown = clipX(csm, 0, xMax);
  const classicShown = clipX(classic, 0, xMax);
  const yMax = niceCeil(Math.max(...csmShown.map(([, y]) => y), fy) * 1.08, 5);

  const elastic = now !== null && now.ratio <= 1; // on the steep first branch: the label goes right of the dot, otherwise above and left
  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;
  const plot = { left: M.left, top: M.top, width: iw, height: ih };
  const zoom = useChartZoom({ kind: "axes", full: { x0: 0, x1: xMax, y0: 0, y1: yMax }, plot, width: W, height: H });
  const { domain } = zoom;
  const { sx, sy } = scales(domain, plot);
  // the labels of the two lines stand where each line leaves the plot on the right (its end when not zoomed)
  const endLabel = (line: Pt[]): [number, number] | null => {
    if (line.length === 0) return null;
    const x = Math.min(line[line.length - 1][0], domain.x1);
    if (x < domain.x0) return null;
    const y = yAt(line, x);
    return [sx(x), Math.min(M.top + ih - 4, Math.max(M.top + 8, sy(y)))];
  };
  const csmEnd = endLabel(csmShown);
  const classicEnd = endLabel(classicShown);

  const hover = useChartHover({ width: W, height: H, left: M.left, right: M.right, xMin: domain.x0, xMax: domain.x1, svg: zoom.svg });
  const hx = hover.x;
  const hStainless = hx === null ? null : yAt(csmShown, hx);
  const hClassic = hx === null ? null : yAt(classicShown, hx);
  const hText =
    hx === null || hStainless === null || hClassic === null
      ? null
      : `${schematic ? "" : `ε/ε_y = ${formatRatio(hx)}, `}stainless ${formatFixed(hStainless, 1)} N/mm², traditional ${formatFixed(hClassic, 1)} N/mm²${hClassic > 0 ? `, ${formatFixed(hStainless / hClassic, 2)} × the traditional stress` : ""}`;
  const hFlip = hx !== null && sx(hx) > W - M.right - 330;

  const gap: Pt[] | null = limitX !== null && limit ? [...clipX(csm, 1, limitX), [limitX, fy], [1, fy]] : null;
  const xTicks: { x: number; label: string }[] = schematic
    ? keyMarks.map((m) => ({ x: m.x, label: m.text.split(",")[0] }))
    : ticksIn(domain.x0, domain.x1, 6).map((v) => ({ x: v, label: String(v) }));
  const xTicksShown = xTicks.filter((t) => t.x >= domain.x0 - 1e-9 && t.x <= domain.x1 + 1e-9);

  return (
    <>
    {zoomable ? <ZoomTools zoom={zoom} /> : null}
    <svg ref={zoom.svg} {...(zoomable ? both(hover.handlers, zoom.handlers) : hover.handlers)} className={`chart hoverable${zoomable ? ` zoomable ${zoom.mode}` : ""}`} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label ?? "Stress against strain: the CSM curve of B.4, the traditional flat line at the yield strength, and the point of the slider"}>
      <defs>
        <pattern id={hatch} width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="6" height="6" className="hatch-ground" />
          <line x1="0" y1="0" x2="0" y2="6" className="hatch-line" />
        </pattern>
        <clipPath id={clip}>
          <rect x={M.left} y={M.top} width={iw} height={ih} />
        </clipPath>
      </defs>
      {ticksIn(domain.y0, domain.y1, 5).map((v) => (
        <g key={v}>
          <path className="grid" d={`M${M.left} ${sy(v)}H${W - M.right}`} />
          <text x={M.left - 8} y={sy(v) + 4} textAnchor="end" className="num">{v}</text>
        </g>
      ))}
      <path className="axis" d={`M${M.left} ${M.top}V${M.top + ih}H${W - M.right}`} />
      {xTicksShown.map((t) => (
        <g key={`${t.x}-${t.label}`}>
          <path className="tick" d={`M${sx(t.x)} ${M.top + ih}v5`} />
          <text x={sx(t.x)} y={M.top + ih + 20} textAnchor="middle" className="num">{svgSymbols(t.label)}</text>
        </g>
      ))}
      <text x={M.left + iw / 2} y={H - 8} textAnchor="middle" className="axis-title">
        {schematic ? "Strain (not to scale)" : svgSymbols("Strain, as a multiple of first yield (ε / ε_y)")}
      </text>
      <text transform={`translate(16 ${M.top + ih / 2}) rotate(-90)`} textAnchor="middle" className="axis-title">Stress, N/mm²</text>

      {csmEnd ? (
        <text x={csmEnd[0] + (compact ? -4 : 8)} y={csmEnd[1] + (compact ? -12 : 4)} textAnchor={compact ? "end" : "start"} className="label ink">Stainless, B.4 curve</text>
      ) : null}
      {classicEnd ? (
        <text x={compact ? sx(Math.min(2, xMax / 4)) : classicEnd[0] + 8} y={classicEnd[1] + (compact ? 22 : 4)} textAnchor="start" className="label muted">{svgSymbols(`Traditional design: flat at f_y = ${formatFixed(fy, 0)}`)}</text>
      ) : null}

      <g clipPath={`url(#${clip})`}>
      <path className="grid strong" d={`M${M.left} ${sy(fy)}H${W - M.right}`} />

      {gap ? <path d={`${path(gap, sx, sy)}Z`} fill={`url(#${hatch})`} className="gap" /> : null}
      <path className="classic" d={path(classicShown, sx, sy)} />
      <path className="curve" d={path(csmShown, sx, sy)} />

      {limitX !== null && limitStress !== null && limit ? (
        <g>
          <path className={`limit${lightStrain ? " lit" : ""}`} d={`M${sx(limitX)} ${sy(limitStress)}V${M.top + ih}`} />
          <text x={sx(limitX)} y={M.top + ih - 8} textAnchor="end" dx={-6} className={`label${lightStrain ? " lit" : ""}`}>strain limit, {formatRatio(limit.ratio)} × first yield</text>
          {lightStress ? (
            <g>
              <path className="limit lit" d={`M${M.left} ${sy(limitStress)}H${sx(limitX)}`} />
              <text x={M.left + 8} y={sy(limitStress) - 8} className="label lit">{svgSymbols(`f_csm = ${formatFixed(limitStress, 1)} N/mm²`)}</text>
            </g>
          ) : null}
        </g>
      ) : null}
      {nowX !== null && nowStress !== null && now ? (
        <g>
          <circle cx={sx(nowX)} cy={sy(nowStress)} r={6} className="dot" />
          <text x={sx(nowX) + (elastic ? 12 : -12)} y={elastic ? Math.min(sy(nowStress) + 4, M.top + ih - 10) : sy(nowStress) - 12} textAnchor={elastic ? "start" : "end"} className="label dot-label">
            {now.ratio === 0 ? "unloaded" : `${formatRatio(now.ratio)} × first yield, ${formatFixed(nowStress, 1)} N/mm²`}
          </text>
        </g>
      ) : null}
      {hx !== null && hStainless !== null && hClassic !== null && hText ? (
        <g className="hover-layer" pointerEvents="none">
          <path className="hover-line" d={`M${sx(hx)} ${M.top}V${M.top + ih}`} />
          <circle cx={sx(hx)} cy={sy(hStainless)} r={4} className="hover-dot" />
          <circle cx={sx(hx)} cy={sy(hClassic)} r={4} className="hover-dot muted" />
          <text x={sx(hx) + (hFlip ? -10 : 10)} y={M.top + 14} textAnchor={hFlip ? "end" : "start"} className="label hover-label">{svgSymbols(hText)}</text>
        </g>
      ) : null}
      </g>
      <ZoomBox zoom={zoom} />
    </svg>
    <p className="hover-readout" aria-live="polite">{hText ? renderSymbols(hText) : "Move over the chart to read the curves."}</p>
    </>
  );
}

/** The B.4 stress-strain curve against the traditional flat line, the gap hatched, and the point the slider stands on. */
export function MaterialView({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const [schematic, setSchematic] = useState(false);
  const model = useMaterialModel(project.inputs, schematic ? "schematic" : "true_scale");
  const data = useStageData(project, loadCase);
  const { step } = useStore();
  // a Key values row that was clicked lights the quantity it stands for here: the strain limit (ε_csm) or its stress (f_csm)
  const lightStrain = step !== null && /^ε_csm/.test(step);
  const lightStress = step !== null && /^f_csm/.test(step);
  const answer = model.data;
  if (!answer) {
    return <p className="canvas-note">{model.isError ? model.error.message : "The curve appears once the material is given."}</p>;
  }
  const last = data?.frames[data.frames.length - 1] ?? null;
  return (
    <div className="chart-view material-view">
      <div className="chart-tools">
        <span className="chart-title">Stress against strain</span>
        <div className="segmented" role="group" aria-label="Strain axis">
          <button type="button" aria-pressed={!schematic} onClick={() => setSchematic(false)}>True scale</button>
          <button type="button" aria-pressed={schematic} onClick={() => setSchematic(true)}>Schematic</button>
        </div>
      </div>
      <MaterialChart
        answer={answer}
        schematic={schematic}
        limit={last ? { stress: last.stress, ratio: last.ratio } : null}
        now={data ? { stress: data.frame.stress, ratio: data.frame.ratio } : null}
        lightStrain={lightStrain}
        lightStress={lightStress}
        zoomable
      />
    </div>
  );
}
