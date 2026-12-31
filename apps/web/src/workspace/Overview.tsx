import { Printer } from "lucide-react";
import { Fragment } from "react";
import { loadCaseName } from "../explain/content";
import { renderSymbols } from "../components/Symbols";
import { LOAD_CASES, type LoadCase, type Project } from "./model";
import { inputRows } from "./overviewData";
import { useHints, useRuns } from "./queries";
import { missingBySection, needsNeutralAxis } from "./requests";
import { formatPercentOne } from "../lib/format";
import { usesFiniteStrip, type DeformationFormState } from "../lib/geometry";
import { headlineOf, notesFor, pathOf, SCOPE_WORDS, scopeFor, type ScopeLine } from "./resultData";
import { WorkingRows } from "./Drawer";
import { CaseBar, TopBar } from "./TopBar";
import { useCase, type CaseView } from "./useCase";

export const PLATE_NOTE = "σ_cr,cs is from the plate formula B.9, for the most slender plate.";
export const FINITE_STRIP_NOTE =
  "σ_cr,cs is from the finite strip signature curve, its first local-scale minimum (B.5.2(2)); the buckling modes are not split into global, distortional and local (G/D/L/O).";

/** Where σ_cr,cs of this section comes from: always said in the notes. */
export function sigmaCrNote(form: DeformationFormState): string {
  if (form.kind === "chs") return "σ_cr,cs is from Formula B.11 for the circular hollow section.";
  if (form.kind === "sigma_cr") return "σ_cr,cs is typed by the user.";
  return usesFiniteStrip(form) ? FINITE_STRIP_NOTE : PLATE_NOTE;
}
export const MID_DISTANCE_NOTE = "Mid-distance approximation of B.6.3.3(3) used.";

const today = () => new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date());

function useAllCases(project: Project): Record<LoadCase, CaseView> {
  return {
    tension: useCase(project, "tension"),
    compression: useCase(project, "compression"),
    bending: useCase(project, "bending"),
    combined: useCase(project, "combined"),
  };
}

const STATUS_WORDS: Record<CaseView["status"]["kind"], string> = {
  computed: "computed",
  calculating: "calculating",
  notApplicable: "not applicable",
  tooSlender: "too slender",
  invalid: "inputs not accepted",
  empty: "waiting",
  waiting: "waiting",
};

function ResistanceRow({ project, loadCase, view }: { project: Project; loadCase: LoadCase; view: CaseView }) {
  const hints = useHints(project.id);
  const { status, data, summaryCase } = view;
  const headline = data ? headlineOf(loadCase, data) : null;
  const path = pathOf(data, summaryCase);
  const clause = path.length > 0 ? path[path.length - 1].clause : null;
  let message: string | null = status.message ?? null;
  if (!headline && !message) {
    if (status.kind === "waiting") {
      const local = Object.values(missingBySection(project.inputs, loadCase, hints)).flat().map((i) => i.label);
      const engine = summaryCase?.status === "waiting" ? summaryCase.missing : [];
      const list = local.length > 0 ? local : engine;
      message = list.length > 0 ? `Still to give: ${list.join(", ")}.` : null;
    } else if (status.kind === "calculating") {
      message = "The engine is working.";
    } else if (status.kind !== "empty") {
      message = summaryCase?.reason ?? null;
    }
  }
  const noResult = status.kind === "waiting" || status.kind === "empty" || status.kind === "calculating" ? "No result yet" : "No result";
  return (
    <tr>
      <th scope="row">{loadCaseName(loadCase, false)}</th>
      {headline ? (
        <>
          <td className="num">
            {headline.value}
            {headline.unit ? ` ${headline.unit}` : ""}
          </td>
          <td>
            <span className="sym">{headline.symbol}</span> {clause ? <span className="badge">{clause}</span> : null}
          </td>
          <td className="num">{headline.comparison ? <>{renderSymbols(headline.comparison.label)} {headline.comparison.format(headline.comparison.traditional)}</> : "–"}</td>
          <td className="num">{headline.gain ? `${headline.gain.fraction < 0 ? "-" : "+"}${formatPercentOne(headline.gain.fraction)}` : "–"}</td>
        </>
      ) : (
        <td colSpan={4} className="none">{noResult}</td>
      )}
      <td>
        <span className={`dot ${status.kind === "computed" ? "ok" : status.kind === "notApplicable" || status.kind === "tooSlender" || status.kind === "invalid" ? "warn" : ""}`} aria-hidden="true" />{" "}
        {STATUS_WORDS[status.kind]}
        {headline?.verdict?.note ? <span className="msg">{renderSymbols(headline.verdict.note)}</span> : null}
        {message ? <span className="msg">{renderSymbols(message)}</span> : null}
      </td>
    </tr>
  );
}

function ScopeTable({ lines }: { lines: { group: string; line: ScopeLine }[] }) {
  if (lines.length === 0) return <p className="empty-line">No scope check has been returned yet: the engine reports them once the inputs are complete.</p>;
  return (
    <table className="ov-table">
      <thead>
        <tr>
          <th>Applies to</th>
          <th>Check</th>
          <th>Result</th>
          <th>Clause</th>
        </tr>
      </thead>
      <tbody>
        {lines.map(({ group, line }, i) => (
          <tr key={i}>
            <th scope="row">{group}</th>
            <td>
              {renderSymbols(line.name)}
              <span className="msg">{renderSymbols(line.reason)}</span>
            </td>
            <td>
              <span className={`dot ${line.status === "satisfied" ? "ok" : line.status === "not_satisfied" ? "warn" : ""}`} aria-hidden="true" /> {SCOPE_WORDS[line.status]}
            </td>
            <td><span className="badge">{line.clause}</span></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** The project as one document: it reads on screen and prints to A4. Every value is the engine's. */
export function Overview({ project }: { project: Project }) {
  useRuns(project);
  const hints = useHints(project.id);
  const cases = useAllCases(project);
  const rows = inputRows(project.inputs);
  const summary = cases.tension.summary;

  // checks that belong to the whole member are listed once, then each load case's own
  const general = (summary?.scope?.checks ?? []).filter((c) => c.case === null || c.case === undefined).map((c) => ({ name: c.name, status: c.status, reason: c.reason, clause: c.clause }));
  const scopeLines: { group: string; line: ScopeLine }[] = general.map((line) => ({ group: "All load cases", line }));
  for (const lc of LOAD_CASES) {
    for (const line of scopeFor(summary, lc)) {
      if (general.some((g) => g.name === line.name && g.clause === line.clause)) continue;
      scopeLines.push({ group: loadCaseName(lc, false), line });
    }
  }

  const engineNotes = LOAD_CASES.flatMap((lc) => notesFor(cases[lc].data, cases[lc].summaryCase, cases[lc].summary)).filter((n, i, all) => all.indexOf(n) === i);
  const usesAxis = needsNeutralAxis(project.inputs, hints);
  const sourceNote = sigmaCrNote(project.inputs.deformation);
  const notes = [sourceNote, ...(usesAxis ? [MID_DISTANCE_NOTE] : []), ...engineNotes.filter((n) => n !== sourceNote && n !== MID_DISTANCE_NOTE)];
  const computed = LOAD_CASES.filter((lc) => (cases[lc].data?.trace ?? []).length > 0);

  return (
    <div className="overview-page">
      <TopBar project={project} active="overview" />
      <CaseBar project={project} active="overview" />
      <main className="page overview">
        <div className="ov-actions">
          <button type="button" className="btn" onClick={() => window.print()}>
            <Printer size={14} aria-hidden="true" /> Print
          </button>
        </div>
        <article className="report" aria-label="Report">
          <header className="report-head">
            <h1>{project.name}</h1>
            <p>
              Design resistances by the Continuous Strength Method, EN 1993-1-4:2025 Annex B. {today()}.
            </p>
            <p className="sources">Every result is the calculation engine's. Values that Annex B does not give are inputs entered by the user.</p>
          </header>

          <section aria-labelledby="ov-inputs">
            <h2 id="ov-inputs">Inputs</h2>
            {rows.length === 0 ? (
              <p className="empty-line">Nothing has been entered in this project.</p>
            ) : (
              <table className="ov-table inputs-table">
                <thead>
                  <tr>
                    <th>Quantity</th>
                    <th className="num">Value</th>
                    <th>Unit</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => (
                    <Fragment key={i}>
                      {i === 0 || rows[i - 1].group !== r.group ? (
                        <tr className="group">
                          <th colSpan={3}>{r.group}</th>
                        </tr>
                      ) : null}
                      <tr>
                        <td>{renderSymbols(r.name)}</td>
                        <td className="num">{r.value}</td>
                        <td>{r.unit}</td>
                      </tr>
                    </Fragment>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section aria-labelledby="ov-res">
            <h2 id="ov-res">Resistances</h2>
            <table className="ov-table res-table">
              <thead>
                <tr>
                  <th>Load case</th>
                  <th className="num">Value</th>
                  <th>Quantity and clause</th>
                  <th className="num">Traditional design</th>
                  <th className="num">Gain</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {LOAD_CASES.map((lc) => (
                  <ResistanceRow key={lc} project={project} loadCase={lc} view={cases[lc]} />
                ))}
              </tbody>
            </table>
          </section>

          <section aria-labelledby="ov-scope">
            <h2 id="ov-scope">Scope of Annex B (B.2)</h2>
            <ScopeTable lines={scopeLines} />
          </section>

          <section aria-labelledby="ov-notes">
            <h2 id="ov-notes">Notes</h2>
            <ul className="ov-notes">
              {notes.map((n, i) => (
                <li key={i}>{renderSymbols(n)}</li>
              ))}
            </ul>
          </section>

          {computed.map((lc) => (
            <section key={lc} className="working-block" aria-labelledby={`ov-work-${lc}`}>
              <h2 id={`ov-work-${lc}`}>Full working: {loadCaseName(lc, false).toLowerCase()}</h2>
              <WorkingRows trace={cases[lc].data!.trace!} follow={false} />
            </section>
          ))}
        </article>
      </main>
    </div>
  );
}
