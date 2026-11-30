import type { ReactNode } from "react";
import { LOAD_CASE_QUESTIONS } from "../explain/content";
import { renderSymbols } from "../components/Symbols";
import type { LoadCase, Project } from "./model";
import { useHints } from "./queries";
import { missingBySection } from "./requests";
import { gainText, headlineOf, pathOf, scopeFor, scopeSummary, whyOf, type Comparison } from "./resultData";
import { StatusBlock } from "./StatusBlock";
import { useStore } from "./store";
import { useCase } from "./useCase";

/** Grey: what traditional design gives. Accent: what the CSM adds. Two tick labels, from the engine's two values. */
export function ComparisonBar({ comparison }: { comparison: Comparison }) {
  const { traditional, csm, label, format } = comparison;
  const top = Math.max(traditional, csm);
  if (!(top > 0)) return null;
  const tradShare = (traditional / top) * 100;
  const csmShare = (csm / top) * 100;
  const gains = csm >= traditional;
  return (
    <div className="cmp" role="img" aria-label={`${label} ${format(traditional)}, CSM ${format(csm)}`}>
      <div className="cmp-labels top">
        <span style={{ right: `${100 - csmShare}%` }}>CSM {format(csm)}</span>
      </div>
      <div className="cmp-bar">
        <span className="cmp-trad" style={{ width: `${gains ? tradShare : csmShare}%` }} />
        {gains ? <span className="cmp-extra" style={{ width: `${csmShare - tradShare}%` }} /> : <span className="cmp-short" style={{ width: `${tradShare - csmShare}%` }} />}
      </div>
      <div className="cmp-labels bottom">
        <span style={{ right: `${100 - tradShare}%` }}>{renderSymbols(label)} {format(traditional)}</span>
      </div>
    </div>
  );
}

/** Result header: the question, then the headline value and its clause, or a status block while there is none. */
export function ResultHeader({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain, openDrawer } = useStore();
  const hints = useHints(project.id);
  const { status, run, data, summary, summaryCase } = useCase(project, loadCase);
  const shown = data ? headlineOf(loadCase, data) : null;
  const path = pathOf(data, summaryCase);
  const clause = path.length > 0 ? path[path.length - 1].clause : null;
  const why = explain ? whyOf(path) : null;
  const scope = scopeFor(summary, loadCase);
  const busy = run.fetching && run.data !== null && status.kind === "computed";
  let block: ReactNode = null;
  if (status.kind === "empty") {
    block = <StatusBlock kind="idle" title="Nothing to calculate yet">Fill in the steps on the left, or open an example from the home page.</StatusBlock>;
  } else if (status.kind === "waiting") {
    // the panel's own list names fields that exist now; the summary's list is from the last complete request, so it can lag
    const local = Object.values(missingBySection(project.inputs, loadCase, hints)).flat().map((i) => i.label);
    const engine = summaryCase?.status === "waiting" ? summaryCase.missing : [];
    const list = local.length > 0 ? local : engine;
    block = <StatusBlock kind="idle" title="Waiting for inputs">{list.length > 0 ? `Still to give: ${list.join(", ")}.` : undefined}</StatusBlock>;
  } else if (status.kind === "calculating") {
    block = <StatusBlock kind="idle" title="Calculating">The engine is working.</StatusBlock>;
  } else if (status.kind === "notApplicable") {
    block = <StatusBlock kind="notApplicable" title="Annex B does not apply here">{status.message ?? summaryCase?.reason ?? undefined}</StatusBlock>;
  } else if (status.kind === "tooSlender") {
    block = <StatusBlock kind="tooSlender" title="Too slender for the CSM">{status.message ?? undefined}</StatusBlock>;
  } else if (status.kind === "invalid") {
    block = <StatusBlock kind="invalid" title="The engine did not accept these inputs">{status.message ?? undefined}</StatusBlock>;
  }
  return (
    <div className={`result-header${busy ? " busy" : ""}`} aria-busy={busy}>
      <div className="rh-main">
        <div className="question">{explain ? LOAD_CASE_QUESTIONS[loadCase] : loadCase === "combined" ? "Combined criterion, B.6.4" : "Design resistance"}</div>
        {shown ? (
          <div className={`headline${shown.verdict ? (shown.verdict.good ? " verdict ok" : " verdict bad") : ""}`} aria-label="Headline value">
            {shown.value}
            {shown.unit ? <span className="head-unit"> {shown.unit}</span> : null}
            <span className="head-symbol sym">{shown.symbol}</span>
            {clause ? <span className="badge">{clause}</span> : null}
          </div>
        ) : (
          <div className="headline" aria-label="Headline value">–</div>
        )}
        {busy ? <div className="calculating">calculating…</div> : null}
      </div>
      {shown ? (
        <div className="rh-side">
          {shown.gain ? <div className="gain">{renderSymbols(gainText(shown.gain, explain))}</div> : null}
          {shown.verdict ? (
            <div className={`gain${shown.verdict.good ? "" : " bad"}`}>
              {shown.verdict.note ? <p>{shown.verdict.note}</p> : null}
              {data && "reason" in data && data.reason ? <p>{renderSymbols(data.reason as string)}</p> : null}
            </div>
          ) : null}
          {shown.comparison ? <ComparisonBar comparison={shown.comparison} /> : null}
          {why ? (
            <p className="why">
              {renderSymbols(why)}{" "}
              <button type="button" className="link" onClick={() => openDrawer("path")}>How the rule was chosen</button>
            </p>
          ) : null}
        </div>
      ) : null}
      {block}
      {scope.length > 0 ? (
        <button type="button" className="link scope-line" onClick={() => openDrawer("values")}>
          B.2 scope: {scopeSummary(scope)}
        </button>
      ) : null}
    </div>
  );
}
