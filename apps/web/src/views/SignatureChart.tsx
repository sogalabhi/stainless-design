import { useId } from "react";
import type { SignatureOut } from "../api/types";
import { formatFixed } from "../lib/format";
import { renderSymbols } from "../components/Symbols";
import { niceCeil, path, yAt, type Pt } from "./chart";
import { both, useChartHover } from "./hover";
import { svgSymbols } from "./svgText";
import { scales, ticksIn, useChartZoom, ZoomBox, ZoomTools } from "./zoom";

const W = 960;
const H = 440;
const M = { left: 72, right: 24, top: 28, bottom: 50 };

/**
 * Ticks of a log axis given in log10 units: 1, 2 and 5 of each decade, or plain ticks of the
 * half-wavelength when the zoom is narrower than that.
 */
export function logTicks(lo: number, hi: number): number[] {
  const ticks: number[] = [];
  for (let decade = Math.floor(lo); decade <= Math.ceil(hi); decade++) {
    for (const m of [1, 2, 5]) {
      const v = Math.log10(m) + decade;
      if (v >= lo - 1e-9 && v <= hi + 1e-9) ticks.push(v);
    }
  }
  if (ticks.length >= 3) return ticks;
  return ticksIn(10 ** lo, 10 ** hi, 5)
    .filter((v) => v > 0)
    .map(Math.log10);
}

const mm = (v: number) => (v >= 100 ? formatFixed(v, 0) : formatFixed(v, 1));

/**
 * B.5.2(2): the finite strip signature curve, σ_cr against the half-wavelength on a log axis, with the
 * local-scale limit and the minimum taken as σ_cr,cs. Short waves are local buckling of the plates; the
 * long end falls to distortional and global buckling, which Annex B leaves to other clauses.
 */
export function SignatureChart({ signature, zoomable = false }: { signature: SignatureOut; zoomable?: boolean }) {
  const points: Pt[] = signature.half_wavelengths.map((l, i) => [Math.log10(l), signature.critical_stresses[i]]);
  const used = signature.minima.find((m) => m.used) ?? null;
  const others = signature.minima.filter((m) => !m.used);
  const x0 = points.length ? points[0][0] : 0;
  const x1 = points.length ? points[points.length - 1][0] : 1;
  // the short waves climb far above σ_cr,cs; three times it keeps the minima readable
  const yMax = niceCeil(Math.max((used?.critical_stress ?? 0) * 3, ...signature.minima.map((m) => m.critical_stress * 1.3), 1), 5);

  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;
  const plot = { left: M.left, top: M.top, width: iw, height: ih };
  const zoom = useChartZoom({ kind: "axes", full: { x0, x1, y0: 0, y1: yMax }, plot, width: W, height: H });
  const clip = `clip-${useId().replace(/:/g, "")}`;
  const { domain } = zoom;
  const { sx, sy } = scales(domain, plot);
  const limitX = Math.log10(signature.local_scale_limit);
  const hover = useChartHover({ width: W, height: H, left: M.left, right: M.right, xMin: domain.x0, xMax: domain.x1, svg: zoom.svg });
  const hx = hover.x;
  const hStress = hx === null || points.length === 0 ? null : yAt(points, hx);
  const hText =
    hx === null || hStress === null
      ? null
      : `half-wavelength ${mm(10 ** hx)} mm (${hx <= limitX ? "local scale" : "distortional or global scale"}): σ_cr = ${formatFixed(hStress, 0)} N/mm²`;
  const hFlip = hx !== null && sx(hx) > W - 380;
  const ux = used ? sx(Math.log10(used.half_wavelength)) : 0;
  const uy = used ? sy(used.critical_stress) : 0;

  return (
    <>
      {zoomable ? <ZoomTools zoom={zoom} /> : null}
      <svg
        ref={zoom.svg}
        {...(zoomable ? both(hover.handlers, zoom.handlers) : hover.handlers)}
        className={`chart hoverable${zoomable ? ` zoomable ${zoom.mode}` : ""}`}
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label="The finite strip signature curve: the critical stress against the half-wavelength, with the local-scale limit and the minimum taken as the local buckling stress"
      >
        <defs>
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
        {logTicks(domain.x0, domain.x1).map((v) => (
          <g key={v}>
            <path className="tick" d={`M${sx(v)} ${M.top + ih}v5`} />
            <text x={sx(v)} y={M.top + ih + 20} textAnchor="middle" className="num">{mm(10 ** v)}</text>
          </g>
        ))}
        <text x={M.left + iw / 2} y={H - 8} textAnchor="middle" className="axis-title">Half-wavelength (mm, log scale)</text>
        <text transform={`translate(16 ${M.top + ih / 2}) rotate(-90)`} textAnchor="middle" className="axis-title">{svgSymbols("Critical stress σ_cr (N/mm²)")}</text>

        {limitX >= domain.x0 && limitX <= domain.x1 ? (
          <g>
            <path className="limit" d={`M${sx(limitX)} ${M.top}V${M.top + ih}`} />
            <text x={sx(limitX)} y={M.top - 8} textAnchor="middle" className="num">{`local scale up to ${mm(signature.local_scale_limit)} mm`}</text>
          </g>
        ) : null}
        <g clipPath={`url(#${clip})`}>
          {points.length > 0 ? <path className="curve" d={path(points, sx, sy)} /> : null}
          {others.map((m) => (
            <g key={m.half_wavelength}>
              <circle cx={sx(Math.log10(m.half_wavelength))} cy={sy(m.critical_stress)} r={4} className="hover-dot muted" />
              <text x={sx(Math.log10(m.half_wavelength))} y={sy(m.critical_stress) + 20} textAnchor="middle" className="label muted">{m.scale}</text>
            </g>
          ))}
          {used ? (
            <g>
              <path className="limit" d={`M${ux} ${uy}V${M.top + ih}`} />
              <circle cx={ux} cy={uy} r={6} className="dot" />
              {/* a short tag: the curve rises on both sides of a minimum, so only the space just under it is free */}
              <text x={ux + 10} y={Math.min(uy + 24, M.top + ih - 8)} className="label dot-label">{svgSymbols("σ_cr,cs")}</text>
            </g>
          ) : null}
          {hx !== null && hStress !== null && hText ? (
            <g className="hover-layer" pointerEvents="none">
              <path className="hover-line" d={`M${sx(hx)} ${M.top}V${M.top + ih}`} />
              <circle cx={sx(hx)} cy={sy(hStress)} r={4} className="hover-dot" />
              <text x={sx(hx) + (hFlip ? -10 : 10)} y={Math.min(M.top + ih - 10, Math.max(M.top + 16, sy(Math.min(hStress, domain.y1)) - 12))} textAnchor={hFlip ? "end" : "start"} className="label hover-label">
                {svgSymbols(hText)}
              </text>
            </g>
          ) : null}
        </g>
        <ZoomBox zoom={zoom} />
      </svg>
      <p className="hover-readout" aria-live="polite">{hText ? renderSymbols(hText) : "Move over the chart to read the curve."}</p>
      <p className="branch">
        {used
          ? renderSymbols(`σ_cr,cs = ${formatFixed(used.critical_stress, 1)} N/mm² at ℓ_cr,cs = ${mm(used.half_wavelength)} mm: the ${signature.rule}`)
          : renderSymbols(signature.rule)}
      </p>
    </>
  );
}
