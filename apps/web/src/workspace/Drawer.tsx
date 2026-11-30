import { ArrowRight } from "lucide-react";
import { useEffect, useRef } from "react";
import { DRAWER_TABS, drawerTabName, whyForClause } from "../explain/content";
import { Latex } from "../components/Latex";
import { renderSymbols } from "../components/Symbols";
import { SOURCE_LABELS } from "../components/Working";
import type { DecisionStepOut, TraceStepOut } from "../api/types";
import type { LoadCase, Project } from "./model";
import { headlineOf, keyRows, notesFor, pathOf, SCOPE_WORDS, scopeFor, showValue } from "./resultData";
import { useStore } from "./store";
import { useCase } from "./useCase";

function Nothing({ children }: { children: string }) {
  return <p className="drawer-empty">{children}</p>;
}

function Chain({ path, resultText, explain }: { path: DecisionStepOut[]; resultText: React.ReactNode; explain: boolean }) {
  return (
    <ol className="chain">
      {path.map((step, i) => {
        const why = explain ? whyForClause(step.clause) : null;
        return (
          <li key={i} className="chain-item">
            <div className="chain-step">
              <div className="chain-n">Step {i + 1}</div>
              <div className="chain-q">{renderSymbols(step.question)}</div>
              <div className="chain-a">
                <strong>{renderSymbols(step.answer)}</strong> <span className="badge">{step.clause}</span>
              </div>
              {why ? <div className="chain-why">{why}</div> : null}
            </div>
            <ArrowRight className="chain-arrow" size={16} aria-hidden="true" />
          </li>
        );
      })}
      <li className="chain-item">
        <div className="chain-step result">
          <div className="chain-n">Result</div>
          <div className="chain-a">{resultText}</div>
        </div>
      </li>
    </ol>
  );
}

/** The trace as a table. `follow` marks and scrolls to the step picked in the drawer; the Overview leaves it off. */
export function WorkingRows({ trace, follow = true }: { trace: TraceStepOut[]; follow?: boolean }) {
  const { step: picked_ } = useStore();
  const step = follow ? picked_ : null;
  const picked = useRef<HTMLTableRowElement | null>(null);
  const first = step === null ? -1 : trace.findIndex((t) => t.symbol === step);
  useEffect(() => {
    picked.current?.scrollIntoView?.({ block: "nearest" });
  }, [step, first]);
  return (
    <table className="working-table">
      <thead>
        <tr>
          <th className="num">No.</th>
          <th>Symbol</th>
          <th>Description</th>
          <th>Formula with the numbers</th>
          <th className="num">Result</th>
          <th>Source</th>
        </tr>
      </thead>
      <tbody>
        {trace.map((t, i) => {
          const shown = showValue(t);
          return (
            <tr key={i} ref={i === first ? picked : undefined} className={i === first ? "picked" : undefined} aria-current={i === first ? "true" : undefined}>
              <td className="num">{i + 1}</td>
              <td className="sym">{renderSymbols(t.symbol)}</td>
              <td>{renderSymbols(t.description)} <span className="badge">{t.clause}</span></td>
              <td className="formula-cell">
                {t.latex ? (
                  <Latex tex={t.latex} display={false} />
                ) : (
                  <>
                    {t.formula && t.formula !== "input" ? <span className="sym">{renderSymbols(t.formula)}</span> : null}
                    {t.substituted && t.substituted !== t.formula ? <> {t.formula && t.formula !== "input" ? "= " : ""}<span>{t.substituted}</span></> : null}
                  </>
                )}
              </td>
              <td className="num">{shown.value} {shown.unit}</td>
              <td className="source">
                {t.source ? (
                  <>
                    <span>{SOURCE_LABELS[t.source.kind] ?? t.source.kind}</span>, {t.source.citation}
                  </>
                ) : null}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

/** The bottom drawer: the decision path, the key values and the full working of the shown load case. */
export function Drawer({ project, loadCase, resizer }: { project: Project; loadCase: LoadCase; resizer?: React.ReactNode }) {
  const { explain, drawer, toggleDrawer, selectStep } = useStore();
  const { status, data, summary, summaryCase } = useCase(project, loadCase);
  const path = pathOf(data, summaryCase);
  const headline = data ? headlineOf(loadCase, data) : null;
  const rows = keyRows(loadCase, data, explain);
  const scope = scopeFor(summary, loadCase);
  const notes = notesFor(data, summaryCase, summary);
  const refused = status.message ?? summaryCase?.reason ?? null;
  const waitingText = (what: string) => (refused && status.kind !== "computed" ? refused : `${what} appears here once the load case is calculated.`);
  const resultText = headline ? (
    <>
      {headline.value}
      {headline.unit ? ` ${headline.unit}` : ""} <span className="sym">{headline.symbol}</span>
    </>
  ) : (
    <>{status.message ?? summaryCase?.reason ?? "No result yet."}</>
  );
  return (
    <footer className="drawer" aria-label="Working">
      {drawer ? resizer : null}
      <div className="drawer-tabs" role="tablist">
        {DRAWER_TABS.map((t) => (
          <button key={t.id} type="button" role="tab" className="tab" aria-selected={drawer === t.id} onClick={() => toggleDrawer(t.id)}>
            {drawerTabName(t.id, explain)}
          </button>
        ))}
      </div>
      {drawer ? (
        <div className={`drawer-body ${drawer}`} role="tabpanel">
          {drawer === "path" ? (
            path.length > 0 || headline ? <Chain path={path} resultText={resultText} explain={explain} /> : <Nothing>{waitingText("The path")}</Nothing>
          ) : null}
          {drawer === "values" ? (
            <>
              {rows.length > 0 ? (
                <div className="kv-grid" role="table" aria-label="Key values">
                  {rows.map((r) => (
                    <div key={r.key} role="row" className={`kv-row${r.step ? " clickable" : ""}`}>
                      {r.step ? (
                        <button type="button" className="kv-hit" onClick={() => selectStep(r.step!)} aria-label={`Show the working of ${r.symbol}`} />
                      ) : null}
                      <span role="cell" className={`kv-symbol${r.step ? " sym" : ""}`}>{renderSymbols(r.symbol)}</span>
                      <span role="cell" className="kv-name">{renderSymbols(r.name)}</span>
                      <span role="cell" className="kv-value">{r.value} <span className="kv-unit">{r.unit}</span></span>
                      <span role="cell" className="kv-clause">{r.clause ? <span className="badge">{r.clause}</span> : null}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <Nothing>{waitingText("The list")}</Nothing>
              )}
              {scope.length > 0 ? (
                <div className="scope">
                  <h3>Scope of Annex B (B.2)</h3>
                  <ul>
                    {scope.map((c, i) => (
                      <li key={i}>
                        <span className={`dot ${c.status === "satisfied" ? "ok" : c.status === "not_satisfied" ? "warn" : ""}`} aria-hidden="true" />
                        <span>
                          {renderSymbols(c.name)}: <strong>{SCOPE_WORDS[c.status]}</strong>. {renderSymbols(c.reason)}
                        </span>
                        <span className="badge">{c.clause}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
              {notes.length > 0 ? (
                <div className="scope">
                  <h3>Notes</h3>
                  <ul className="notes">
                    {notes.map((n, i) => (
                      <li key={i}>{renderSymbols(n)}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </>
          ) : null}
          {drawer === "working" ? (data?.trace && data.trace.length > 0 ? <WorkingRows trace={data.trace} /> : <Nothing>{waitingText("The working")}</Nothing>) : null}
        </div>
      ) : null}
    </footer>
  );
}
