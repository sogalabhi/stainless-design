import { Pause, Play } from "lucide-react";
import { useEffect, useRef } from "react";
import { renderSymbols } from "../components/Symbols";
import { formatFixed, formatPercentOne, formatRatio, knM } from "../lib/format";
import { frameIndex, shareOfIndex, stageViewOf } from "../views/frames";
import { usePlay } from "../views/play";
import { svgSymbols } from "../views/svgText";
import { band, BEAM, bent, fibre, stressBlock, yieldDepths } from "./beamShape";
import type { Reference } from "./reference";
import { headlineOf } from "./resultData";
import { useStore } from "./store";

const GRID = [-0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75];
/** the inner faces of the flanges of the reference section, as a share of the half depth (t_f = 8.5, h = 200) */
const FLANGE = 1 - (2 * 8.5) / 200;

/** The opening of the home page: the reference beam loaded through the engine's own frames, from nothing to the strain limit. */
export function BeamHero({ reference, share, setShare }: { reference: Reference; /** 0 to 1 along the frames; the page holds it, so the chart below follows the beam */ share: number; setShare: (share: number) => void }) {
  const store = useStore();
  const bending = reference.bending.data ?? null;
  const view = stageViewOf("bending", bending);
  const headline = bending ? headlineOf("bending", bending) : null;
  const { playing, play, stop } = usePlay(setShare, 3600);
  const started = useRef(false);
  const ready = view !== null;
  useEffect(() => {
    if (!ready || started.current) return;
    started.current = true;
    play();
  }, [ready, play]);

  const frames = view?.frames.frames ?? [];
  const index = frameIndex(frames.length, share);
  const frame = frames[index] ?? null;
  const fy = view?.frames.yield_stress ?? 0;
  const shape = bent(frame && view ? frame.ratio / view.ratio : 0);
  const zone = frame ? yieldDepths(frame, fy) : null;
  const block = frame && frame.ratio > 0 ? stressBlock(shape, frame, fy) : null;
  const passes = frames.findIndex((f) => f.marks.includes("passes_mpl"));
  const yields = frames.findIndex((f) => f.marks.includes("first_yield"));
  const plastic = headline?.comparison ?? null;
  const beyond = passes >= 0 && index >= passes;
  const atLimit = frames.length > 0 && index === frames.length - 1;

  let state = reference.error ? "The engine did not answer, so the beam stays unloaded." : "Calculating the beam…";
  if (frame) {
    if (index === 0) state = "Unloaded.";
    else if (yields >= 0 && index < yields) state = "Elastic: no fibre has reached the yield strength.";
    else if (!beyond) state = "The outer fibres have yielded and go on gaining strength.";
    else if (atLimit && headline?.gain) state = `The strain limit of Annex B: ${formatPercentOne(headline.gain.fraction)} above the yield-based resistance.`;
    else state = "Past the yield-based resistance, and still gaining.";
  }

  const topEdge = shape.at(1, 1, fy * BEAM.stress);
  const fyFoot = shape.at(1, -1, fy * BEAM.stress);
  const peak = frame ? shape.at(1, 1, Math.abs(frame.stress) * BEAM.stress) : topEdge;
  const m0 = shape.at(-1, -0.8, -20);
  const m1 = shape.at(-1, 0.8, -20);

  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="hero-inner">
        <div className="hero-text">
          <h1 id="hero-title">Stainless steel does not stop at yield</h1>
          <p>
            Most design rules do. This tool calculates cross-section resistance by the continuous strength method of EN 1993-1-4 Annex B, which counts the strength the steel gains as it strains, and shows every step.
          </p>
          <div className="row">
            <button type="button" className="btn primary large" onClick={() => store.createProject()}>New project</button>
            <a className="hero-link" href="#examples" onClick={(e) => { e.preventDefault(); document.getElementById("examples")?.scrollIntoView({ behavior: "smooth" }); }}>See the examples</a>
          </div>
        </div>
        <div className="hero-figure">
          <svg viewBox="0 0 800 300" className="beam" role="img" aria-label={frame ? `The reference beam in bending at ${formatRatio(frame.ratio)} times the yield strain` : "The reference beam, unloaded"}>
            <path d={band(shape, 1, -1)} className="beam-steel" />
            {zone ? (
              <>
                <path d={band(shape, 1, zone.top)} className="beam-gain" />
                <path d={band(shape, zone.bottom, -1)} className="beam-gain" />
              </>
            ) : null}
            {GRID.map((s) => {
              const [a, b] = [shape.at(s, FLANGE), shape.at(s, -FLANGE)];
              return <path key={s} d={`M${a[0]} ${a[1]}L${b[0]} ${b[1]}`} className="beam-plane" />;
            })}
            <path d={fibre(shape, 0)} className="beam-neutral" />
            <path d={fibre(shape, FLANGE)} className="beam-flange" />
            <path d={fibre(shape, -FLANGE)} className="beam-flange" />
            <path d={band(shape, 1, -1)} className="beam-outline" />
            {frame && frame.ratio > 0 ? (
              <g className="beam-moment">
                <defs>
                  <marker id="beam-head" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" /></marker>
                </defs>
                <path d={`M${m0[0]} ${m0[1]}Q${(m0[0] + m1[0]) / 2 - 52} ${(m0[1] + m1[1]) / 2} ${m1[0]} ${m1[1]}`} markerEnd="url(#beam-head)" />
                <text x={(m0[0] + m1[0]) / 2 - 40} y={(m0[1] + m1[1]) / 2 + 6} textAnchor="end">M</text>
              </g>
            ) : null}
            {block && frame ? (
              <g>
                <path d={block.compression} className="block-comp" />
                <path d={block.tension} className="block-tens" />
                {block.above.map((p) => <path key={p} d={p} className="block-gain" />)}
                <path d={`M${topEdge[0]} ${topEdge[1]}L${fyFoot[0]} ${fyFoot[1]}`} className="block-fy" />
                <text x={fyFoot[0]} y={fyFoot[1] + 20} textAnchor="middle" className="beam-label">{svgSymbols(`f_y = ${formatFixed(fy, 0)}`)}</text>
                <text x={peak[0] + 12} y={peak[1] + 4} className="beam-label strong">{formatFixed(Math.abs(frame.stress), 0)} N/mm²</text>
              </g>
            ) : null}
          </svg>
          <div className="hero-control">
            <button type="button" className="play" onClick={playing ? stop : play} disabled={!ready} aria-label={playing ? "Pause the beam" : "Load the beam again"}>
              {playing ? <Pause size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
            </button>
            <input
              type="range"
              className="strain-range"
              aria-label="Strain in the beam"
              min={0}
              max={Math.max(frames.length - 1, 1)}
              step={1}
              value={index}
              disabled={!ready}
              aria-valuetext={frame ? `${formatRatio(frame.ratio)} times first yield` : undefined}
              style={{ "--yield": `${(yields >= 0 ? shareOfIndex(frames.length, yields) : 1) * 100}%` } as React.CSSProperties}
              onChange={(e) => { stop(); setShare(shareOfIndex(frames.length, Number(e.target.value))); }}
            />
            <div className="hero-moment">{frame && frame.resistance !== null ? <><strong>{formatFixed(knM(frame.resistance), 1)}</strong> kN·m</> : "–"}</div>
          </div>
          <p className="hero-state">
            <span>{state}</span>
            {plastic ? <span>Yield-based: {renderSymbols(plastic.label)} = {plastic.format(plastic.traditional)}</span> : null}
          </p>
          <p className="hero-caption">{reference.example?.name ?? "Rolled I"}. Stresses and moments are the engine's; the curvature is exaggerated. Amber is steel stressed above {renderSymbols("f_y")}.</p>
        </div>
      </div>
    </section>
  );
}
