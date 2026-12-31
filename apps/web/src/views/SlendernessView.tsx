import { formatFixed } from "../lib/format";
import type { DeformationResponse } from "../api/types";
import type { LoadCase, Project } from "../workspace/model";
import { useBaseCurve } from "../workspace/queries";
import { niceCeil, niceTicks, path, tracePoints, yAt, type Pt } from "./chart";
import { svgSymbols } from "./svgText";
import { useChartHover } from "./hover";
import { renderSymbols } from "../components/Symbols";

const W = 960;
const H = 440;
const M = { left: 64, right: 24, top: 24, bottom: 50 };

/** Formula B.6 is the base curve of sections of flat plates, B.7 that of circular hollow sections; each has two branches. */
function branchText(zone: DeformationResponse["strain_limit"]["zone"], family: DeformationResponse["family"]): string {
  const formula = family === "circular_hollow" ? "B.7" : "B.6";
  if (zone === "stocky") return `stocky: the first branch of the base curve (${formula})`;
  if (zone === "slender") return `slender: the second branch of the base curve (${formula})`;
  return "beyond the CSM limit: no strain limit";
}

/** The drawing alone: the base curve of B.6 and B.7 with the section's point, the cap and the branch it sits on. */
export function SlendernessChart({ answer }: { answer: DeformationResponse }) {
  const limit = answer.strain_limit;
  const lambda = answer.slenderness.value;
  const curve: Pt[] = tracePoints(answer.figure, "Base curve");
  const before: Pt[] = tracePoints(answer.figure, "Formula before");
  // the width of the engine's chart: the end of its last zone
  const zones = ((answer.figure.layout as { shapes?: { type?: string; x1?: number }[] } | undefined)?.shapes ?? []).filter((s) => s.type === "rect");
  const xMax = zones.length ? Math.max(...zones.map((s) => s.x1 ?? 0)) : Math.max(limit.upper, lambda) * 1.15;
  const yMax = niceCeil(limit.cap * 1.15, 5);

  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;
  const sx = (v: number) => M.left + (v / xMax) * iw;
  const sy = (v: number) => M.top + ih - (Math.min(v, yMax) / yMax) * ih;
  const ratio = limit.strain_ratio;
  const px = sx(lambda);
  const py = sy(ratio ?? 0);
  const flip = px > W - 320;
  const hover = useChartHover({ width: W, height: H, left: M.left, right: M.right, xMax });
  const hx = hover.x;
  // the allowed strain is read on the engine's curve; beyond the CSM limit there is none
  const hRatio = hx === null || curve.length === 0 || hx > limit.upper ? null : Math.min(yAt(curve, hx), limit.cap);
  const hZone = hx === null ? null : hx <= limit.switch ? "stocky" : hx <= limit.upper ? "slender" : "beyond the CSM limit";
  const hText =
    hx === null
      ? null
      : `λ_cs = ${formatFixed(hx, 3)} (${hZone}): ${hRatio === null ? "no strain limit" : `allowed strain ε_csm/ε_y = ${formatFixed(hRatio, 2)}`}`;
  const hFlip = hx !== null && sx(hx) > W - 360;
  const lines: [number, string][] = [
    [limit.switch, `${formatFixed(limit.switch, 2)}`],
    [limit.upper, `${formatFixed(limit.upper, 2)}`],
  ];

  return (
    <>
    <svg ref={hover.svg} {...hover.handlers} className="chart hoverable" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="The allowed strain against the relative slenderness of the section, with the base curve, the cap and this section's point">
      {niceTicks(yMax, 5).map((v) => (
        <g key={v}>
          <path className="grid" d={`M${M.left} ${sy(v)}H${W - M.right}`} />
          <text x={M.left - 8} y={sy(v) + 4} textAnchor="end" className="num">{v}</text>
        </g>
      ))}
      <path className="axis" d={`M${M.left} ${M.top}V${M.top + ih}H${W - M.right}`} />
      {niceTicks(xMax, 8).map((v) => (
        <g key={v}>
          <path className="tick" d={`M${sx(v)} ${M.top + ih}v5`} />
          <text x={sx(v)} y={M.top + ih + 20} textAnchor="middle" className="num">{v}</text>
        </g>
      ))}
      <text x={M.left + iw / 2} y={H - 8} textAnchor="middle" className="axis-title">{svgSymbols("Relative slenderness λ_cs")}</text>
      <text transform={`translate(16 ${M.top + ih / 2}) rotate(-90)`} textAnchor="middle" className="axis-title">{svgSymbols("Allowed strain ε_csm / ε_y")}</text>

      {lines.map(([x, label]) => (
        <g key={label}>
          <path className="limit" d={`M${sx(x)} ${M.top}V${M.top + ih}`} />
          <text x={sx(x)} y={M.top - 6} textAnchor="middle" className="num">{label}</text>
        </g>
      ))}
      <text x={(sx(0) + sx(limit.switch)) / 2} y={M.top + 16} textAnchor="middle" className="label muted">stocky</text>
      <text x={(sx(limit.switch) + sx(limit.upper)) / 2} y={M.top + 16} textAnchor="middle" className="label muted">slender</text>
      <text x={(sx(limit.upper) + sx(xMax)) / 2} y={M.top + 16} textAnchor="middle" className="label muted">not allowed</text>

      <path className="limit" d={`M${M.left} ${sy(limit.cap)}H${W - M.right}`} />
      <text x={sx(limit.switch) + 8} y={sy(limit.cap) - 7} className="label">
        {svgSymbols(`cap = min(Ω, C_1 ε_u/ε_y) = ${formatFixed(limit.cap, 0)}, set by ${limit.cap_label}`)}
      </text>

      {before.length > 0 ? (
        <g>
          <path className="classic" d={path(before, sx, sy)} />
          <text x={sx(before[0][0]) + 8} y={sy(before[0][1]) + 4} className="label muted">formula before the cap</text>
        </g>
      ) : null}
      {curve.length > 0 ? <path className="curve" d={path(curve, sx, sy)} /> : null}

      <g>
        {ratio !== null ? <path className="limit" d={`M${px} ${py}V${M.top + ih}`} /> : null}
        <circle cx={px} cy={ratio !== null ? py : M.top + ih} r={6} className="dot" />
        <text x={px + (flip ? -12 : 12)} y={(ratio !== null ? py : M.top + ih) - 14} textAnchor={flip ? "end" : "start"} className="label dot-label">
          {svgSymbols(`λ_cs = ${formatFixed(lambda, 3)}`)}{ratio !== null ? svgSymbols(`, ε_csm/ε_y = ${formatFixed(ratio, 2)}`) : ", beyond the limit"}
        </text>
      </g>
      {hx !== null && hText ? (
        <g className="hover-layer" pointerEvents="none">
          <path className="hover-line" d={`M${sx(hx)} ${M.top}V${M.top + ih}`} />
          {hRatio !== null ? <circle cx={sx(hx)} cy={sy(hRatio)} r={4} className="hover-dot" /> : null}
          <text x={sx(hx) + (hFlip ? -10 : 10)} y={sy(limit.cap * 0.62)} textAnchor={hFlip ? "end" : "start"} className="label hover-label">{svgSymbols(hText)}</text>
        </g>
      ) : null}
    </svg>
      <p className="hover-readout" aria-live="polite">{hText ? renderSymbols(hText) : "Move over the chart to read the curve."}</p>
      <p className="branch">{branchText(limit.zone, answer.family)}{limit.capped ? `. The curve gives ${formatFixed(limit.raw_ratio ?? 0, 1)}, held at the cap.` : ""}</p>
    </>
  );
}

/** How far the section may strain: the base curve of B.6 and B.7 with this section's point, the cap and the branch it sits on. */
export function SlendernessView({ project, loadCase }: { project: Project; loadCase: Exclude<LoadCase, "tension" | "combined"> }) {
  const query = useBaseCurve(project.inputs, loadCase);
  const answer = query.data;
  if (!answer) {
    return <p className="canvas-note">{query.isError ? query.error.message : "The curve appears once the section and the factors are given."}</p>;
  }
  return (
    <div className="chart-view slenderness-view">
      <div className="chart-tools">
        <span className="chart-title">Allowed strain against slenderness</span>
      </div>
      <SlendernessChart answer={answer} />
    </div>
  );
}
