import type { ApiError } from "../api/client";
import type { BendingResponse, CombinedResponse, CompressionResponse, TensionResponse } from "../api/types";
import { emptyInputs, type Inputs, type LoadCase } from "./model";
import { missingCount, missingBySection, type StepKey } from "./requests";

export { missingBySection, type StepKey };

export type Result = TensionResponse | CompressionResponse | BendingResponse | CombinedResponse;

/** What the last request of a load case came back with. Kept in the store, not in the project. */
export type RunRecord = { data: Result | null; error: ApiError | null; fetching: boolean };
export const emptyRun: RunRecord = { data: null, error: null, fetching: false };

export type CaseState = "empty" | "waiting" | "ready";

export function isEmptyProject(inputs: Inputs): boolean {
  return JSON.stringify(inputs) === JSON.stringify(emptyInputs());
}

/** Whether every input of the load case is given (the engine may still refuse them). */
export function caseState(inputs: Inputs, loadCase: LoadCase): CaseState {
  if (isEmptyProject(inputs)) return "empty";
  return missingCount(inputs, loadCase) === 0 ? "ready" : "waiting";
}

export type LoadStatusKind = "computed" | "calculating" | "notApplicable" | "tooSlender" | "invalid" | "empty" | "waiting";
export type LoadStatus = { kind: LoadStatusKind; message: string | null };

/** The engine says "too slender" as a NotApplicableError whose text starts like this; every other one is a rule that does not apply. */
const TOO_SLENDER = /^The cross-section is too slender/;

export function loadStatus(inputs: Inputs, run: RunRecord, hasRequest: boolean): LoadStatus {
  if (!hasRequest) return { kind: isEmptyProject(inputs) ? "empty" : "waiting", message: null };
  if (run.error) {
    if (run.error.errorType === "NotApplicableError") {
      return { kind: TOO_SLENDER.test(run.error.message) ? "tooSlender" : "notApplicable", message: run.error.message };
    }
    return { kind: "invalid", message: run.error.message };
  }
  if (run.data) return { kind: "computed", message: null };
  return { kind: "calculating", message: null };
}

/** The dot colour of a status: green computed, amber where the rule does not apply or the inputs were refused, grey otherwise. */
export function dotClass(kind: LoadStatusKind): "ok" | "warn" | "" {
  if (kind === "computed") return "ok";
  if (kind === "notApplicable" || kind === "tooSlender" || kind === "invalid") return "warn";
  return "";
}
