import { useEffect, useRef, useState, type ReactNode } from "react";
import { renderSymbols } from "../components/Symbols";
import { formatFixed, formatPercentOne } from "../lib/format";
import { MaterialChart } from "../views/MaterialView";
import { SlendernessChart } from "../views/SlendernessView";
import { frameIndex, stageViewOf } from "../views/frames";
import { REFERENCE_EXAMPLE, type Reference } from "./reference";
import { headlineOf, type Headline } from "./resultData";
import { navigate } from "./route";
import { useStore } from "./store";
import type { LoadCase } from "./model";

const ROWS: { loadCase: Exclude<LoadCase, "combined">; name: string }[] = [
  { loadCase: "tension", name: "Tension" },
  { loadCase: "compression", name: "Compression" },
  { loadCase: "bending", name: "Bending" },
];

function headlines(ref: Reference): { loadCase: Exclude<LoadCase, "combined">; name: string; headline: Headline | null }[] {
  const data = { tension: ref.tension.data, compression: ref.compression.data, bending: ref.bending.data };
  return ROWS.map((r) => ({ ...r, headline: data[r.loadCase] ? headlineOf(r.loadCase, data[r.loadCase]!) : null }));
}

/** True once the element has been on screen; true at once where the browser cannot tell. */
function useSeen() {
  const ref = useRef<HTMLSpanElement>(null);
  const [seen, setSeen] = useState(typeof IntersectionObserver === "undefined");
  useEffect(() => {
    if (seen || !ref.current) return;
    const observer = new IntersectionObserver((entries) => { if (entries.some((e) => e.isIntersecting)) setSeen(true); }, { threshold: 1 });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [seen]);
  return { ref, seen };
}

function Bar({ traditional, csm }: { traditional: number; csm: number }) {
  const top = Math.max(traditional, csm);
  const gains = csm >= traditional;
  const { ref, seen } = useSeen();
  return (
    <span ref={ref} className={`cmp-bar story-bar${seen ? " seen" : ""}`} aria-hidden="true">
      <span className="cmp-trad" style={{ width: `${((gains ? traditional : csm) / top) * 100}%` }} />
      {gains ? <span className="cmp-extra" style={{ width: `${((csm - traditional) / top) * 100}%` }} /> : <span className="cmp-short" style={{ width: `${((traditional - csm) / top) * 100}%` }} />}
    </span>
  );
}

function Table({ data }: { data: Reference }) {
  return (
    <table className="story-table">
      <caption>Design resistance of the reference section, traditional design against the CSM</caption>
      <thead>
        <tr>
          <th scope="col">Load case</th>
          <th scope="col" className="num">Traditional</th>
          <th scope="col" className="num">CSM</th>
          <th scope="col" className="num">Gain</th>
          <th scope="col"><span className="sr-only">Comparison</span></th>
        </tr>
      </thead>
      <tbody>
        {headlines(data).map(({ loadCase, name, headline }) => {
          const c = headline?.comparison ?? null;
          return (
            <tr key={loadCase}>
              <th scope="row">{name}</th>
              {headline && c ? (
                <>
                  <td className="num">{renderSymbols(c.label)} = {c.format(c.traditional)}</td>
                  <td className="num">{headline.symbol} = {headline.value} {headline.unit}</td>
                  <td className="num">{headline.gain ? `${headline.gain.fraction < 0 ? "-" : "+"}${formatPercentOne(headline.gain.fraction)}` : "none"}</td>
                  <td className="bar-cell"><Bar traditional={c.traditional} csm={c.csm} /></td>
                </>
              ) : (
                <td colSpan={4} className="none">no result</td>
              )}
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function Figure({ title, children, caption }: { title: string; children: ReactNode; caption: ReactNode }) {
  return (
    <figure className="story-figure" aria-label={title}>
      {children}
      <figcaption>{caption}</figcaption>
    </figure>
  );
}

/** The two questions of the home page, answered with the engine's figures for the reference section. */
export function WhyStory({ reference: ref, beamShare }: { reference: Reference; /** where the beam at the top of the page stands */ beamShare: number }) {
  const store = useStore();
  const { material, base, bending } = ref;
  const answer = material.data;
  const fy = answer?.material.fy;
  const view = stageViewOf("bending", bending.data ?? null);
  const last = view ? view.frames.frames[view.frames.frames.length - 1] : null;
  const now = view ? view.frames.frames[frameIndex(view.frames.frames.length, beamShare)] : null;
  const limit = base.data?.strain_limit;
  return (
    <div className="story">
      <section aria-labelledby="why-steel">
        <div className="story-text">
        <h2 id="why-steel">Why stainless steel</h2>
        <p className="story-lede">
          Reference section: {ref.example?.name ?? "rolled I"}. Every figure below is calculated by the engine for it when this page opens.
        </p>
        {ref.loading ? <p className="story-state" role="status">Calculating the reference section…</p> : null}
        {ref.error ? <p className="story-state error" role="alert">The figures could not be calculated: {ref.error.message}</p> : null}
        <p>
          Stainless steel has no sharp yield point. Its stress-strain curve is rounded and keeps rising after the yield strength{fy !== undefined ? <> <span className="sym">f<sub>y</sub></span> = {formatFixed(fy, 0)} N/mm²</> : null}, and the steel is ductile, so a stocky section can use that extra strength before it buckles (EN 1993-1-4, Annex B.4). Traditional design stops at <span className="sym">f<sub>y</sub></span> (8.2).
        </p>
        </div>
        <div className="story-side">
        {answer ? (
          <Figure
            title="Stress against strain of the grade"
            caption={renderSymbols(`Stress against strain of the grade, from the engine (B.4). The flat dashed line is traditional design at f_y. The hatched part is the strength above f_y that strain hardening adds${last ? "; the vertical line is the strain this section may reach in bending, and the point follows the beam at the top of the page" : ""}.`)}
          >
            <MaterialChart
              answer={answer}
              schematic={false}
              compact
              limit={last ? { stress: last.stress, ratio: last.ratio } : null}
              now={now ? { stress: now.stress, ratio: now.ratio } : null}
              label="Stress against strain of the grade: the rounded CSM curve rises above the flat traditional line at the yield strength, and the area between them is hatched"
            />
          </Figure>
        ) : null}
        </div>
      </section>

      <section aria-labelledby="why-csm">
        <div className="story-text">
        <h2 id="why-csm">Why the continuous strength method</h2>
        <p>
          Traditional design (8.2) limits the section to <span className="sym">f<sub>y</sub></span> and ignores strain hardening, so it leaves unused strength that stainless steel really has. The CSM (Annex B) lets the section reach a strain above first yield. How far depends on how slender its plates are, from the base curve (B.6, B.7). It then reads the stress from the material curve at that strain.
        </p>
        <h3>Where it does not help</h3>
        <ul className="story-limits">
          <li>
            {limit ? (
              <>Above <span className="sym">λ<sub>cs</sub></span> = {formatFixed(limit.switch, 2)} the allowed strain is no more than first yield, so there is no gain over traditional design. Above {formatFixed(limit.upper, 2)} the method does not apply.</>
            ) : (
              <>Slender sections gain nothing, and above the upper slenderness limit the method does not apply.</>
            )}{" "}
            In compression the gain depends on the slenderness of the plates.
          </li>
          <li>Annex B gives cross-section resistance only. Member buckling (8.3) and shear are not covered.</li>
          <li>
            What is not built yet is listed in{" "}
            <button type="button" className="link" onClick={() => navigate({ page: "help" })}>Help, What is not built</button>.
          </li>
        </ul>
        </div>
        <div className="story-side">
        {base.data ? (
          <Figure
            title="Allowed strain against slenderness"
            caption="Allowed strain against slenderness, from the engine for the reference section in compression, with the section's own point."
          >
            <SlendernessChart answer={base.data} />
          </Figure>
        ) : null}
        <Table data={ref} />
        <p className="story-note">
          Each row is the same section, material and factors, calculated once by the engine with the traditional formula and once with the CSM. Open the project to see the working.
        </p>
        <div className="story-actions">
          <button type="button" className="btn primary" onClick={() => store.openExample(REFERENCE_EXAMPLE)}>Open this section as a project</button>
          <button type="button" className="btn" onClick={() => store.createProject()}>Start an empty project</button>
        </div>
        </div>
      </section>
    </div>
  );
}
