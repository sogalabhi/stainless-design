import type { LoadCase } from "./model";

const HEAD = 3.2;
const right = (x: number, y: number) => `M${x - HEAD} ${y - HEAD}L${x} ${y}L${x - HEAD} ${y + HEAD}`;
const left = (x: number, y: number) => `M${x + HEAD} ${y - HEAD}L${x} ${y}L${x + HEAD} ${y + HEAD}`;

/** The load on a short member, as a structural sketch: pull, press, bend, or press and bend. */
export function CaseIcon({ loadCase }: { loadCase: LoadCase }) {
  const bends = loadCase === "bending" || loadCase === "combined";
  return (
    <svg className={`case-icon ${loadCase}`} width="46" height="24" viewBox="0 0 46 24" aria-hidden="true">
      <path className="member" d={bends ? "M12 9Q23 16 34 9L35.5 14Q23 21.5 10.5 14Z" : "M12 9.5H34V14.5H12Z"} />
      {loadCase === "tension" ? <g className="pull"><path className="l" d={`M10 12H2${left(2, 12)}`} /><path className="r" d={`M36 12H44${right(44, 12)}`} /></g> : null}
      {loadCase === "compression" ? <g className="press"><path className="l" d={`M1 12H9.5${right(9.5, 12)}`} /><path className="r" d={`M45 12H36.5${left(36.5, 12)}`} /></g> : null}
      {bends ? <g className="turn"><path d="M7 17Q1.5 10.5 8 5M8.4 9L8 5L4.2 5.4" /><path d="M39 17Q44.500 10.500 38 5M37.600 9L38 5L41.800 5.400" /></g> : null}
      {loadCase === "combined" ? <g className="press"><path d={`M15.500 3.500H21.500${right(21.5, 3.5)}`} /><path d={`M30.500 3.500H24.500${left(24.5, 3.5)}`} /></g> : null}
    </svg>
  );
}
