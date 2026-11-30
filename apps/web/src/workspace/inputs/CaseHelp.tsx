import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { Latex } from "../../components/Latex";
import type { LoadCase } from "../model";

const TOPIC: Record<LoadCase, string> = { tension: "tension", compression: "compression", bending: "bending", combined: "bending" };

/** The symbols of the load case from the engine's glossary: name, unit and clause, one line each. */
export function CaseHelp({ loadCase }: { loadCase: LoadCase }) {
  const topic = TOPIC[loadCase];
  const query = useQuery({ queryKey: ["symbols", topic], queryFn: () => api.symbols(topic), staleTime: Infinity });
  if (!query.data || query.data.length === 0) return null;
  return (
    <details className="symbols-list">
      <summary>Symbols used here</summary>
      <dl>
        {query.data.map((entry) => (
          <div key={entry.symbol} className="symbol-row">
            <dt>
              <Latex tex={entry.latex} display={false} />
            </dt>
            <dd>
              {entry.name}
              {entry.unit ? `, ${entry.unit}` : ""}
              {entry.clause ? ` (${entry.clause})` : ""}
            </dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
