import type { ReactNode } from "react";

export type StatusKind = "computed" | "notApplicable" | "tooSlender" | "idle";

/** A dot, a bold title and a body: the empty, waiting, not applicable and too slender states of a load case. */
export function StatusBlock({ kind, title, children }: { kind: StatusKind; title: string; children?: ReactNode }) {
  const dot = kind === "computed" ? "ok" : kind === "idle" ? "" : "warn";
  return (
    <div className="status-block" role="status">
      <span className={`dot ${dot}`} aria-hidden="true" />
      <div>
        <strong>{title}</strong>
        {children ? <p>{children}</p> : null}
      </div>
    </div>
  );
}
