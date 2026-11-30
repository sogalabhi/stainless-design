import type { SummaryCaseOut, SummaryResponse } from "../api/types";
import { SUMMARY_KEYS, type LoadCase, type Project } from "./model";
import { useLoadStatus } from "./queries";
import { emptyRun, type LoadStatus, type Result, type RunRecord } from "./status";
import { useStore } from "./store";

export type CaseView = {
  status: LoadStatus;
  run: RunRecord;
  /** the engine's answer, only while the status says computed */
  data: Result | null;
  summary: SummaryResponse | null;
  summaryCase: SummaryCaseOut | undefined;
};

/** Everything the result header and the drawer read about one load case of the project. */
export function useCase(project: Project, loadCase: LoadCase): CaseView {
  const { runs, summaries } = useStore();
  const status = useLoadStatus(project, loadCase);
  const run = runs[project.id]?.[loadCase] ?? emptyRun;
  const summary = summaries[project.id] ?? null;
  const summaryCase = summary?.cases?.find((c) => SUMMARY_KEYS[loadCase].includes(c.key));
  return { status, run, data: status.kind === "computed" ? run.data : null, summary, summaryCase };
}
