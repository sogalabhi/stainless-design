import type { ReactNode } from "react";
import { renderSymbols } from "../components/Symbols";

export type StatusKind = "computed" | "notApplicable" | "tooSlender" | "invalid" | "idle";

/** A dot, a bold title and a body: the empty, waiting, not applicable and too slender states of a load case. */
export function StatusBlock({ kind, title, children }: { kind: StatusKind; title: string; children?: ReactNode }) {
  const dot = kind === "computed" ? "ok" : kind === "idle" ? "" : "warn";
  return (
    <div className="status-block" role="status">
      <span className={`dot ${dot}`} aria-hidden="true" />
      <div>
        <strong>{title}</strong>
        {children ? <p>{typeof children === "string" ? renderSymbols(children) : children}</p> : null}
      </div>
    </div>
  );
}
