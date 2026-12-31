import type { DeformationFormState } from "../lib/geometry";
import { pathData, sectionOutline } from "../lib/sectionOutline";

type Box = { width: number; height: number };
type Shape = Box & { solid: string | null; plates: { x1: number; y1: number; x2: number; y2: number; t: number }[] };

/** What to draw for a section, in mm centred on its box: a template's outline, or the plates of a custom one. */
export function sectionShape(d: DeformationFormState): Shape | null {
  if (d.custom) {
    const at = (id: number | null) => d.nodes.find((n) => n.id !== null && n.id === id && n.x !== null && n.y !== null);
    const plates = d.links.flatMap((l) => {
      const a = at(l.from);
      const b = at(l.to);
      return a && b && l.thickness ? [{ x1: a.x!, y1: -a.y!, x2: b.x!, y2: -b.y!, t: l.thickness }] : [];
    });
    if (plates.length === 0) return null;
    const xs = plates.flatMap((p) => { const e = p.x1 === p.x2 ? p.t / 2 : 0; return [p.x1 - e, p.x2 + e, p.x1 + e, p.x2 - e]; });
    const ys = plates.flatMap((p) => { const e = p.y1 === p.y2 ? p.t / 2 : 0; return [p.y1 - e, p.y2 + e, p.y1 + e, p.y2 - e]; });
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2];
    return { width: x1 - x0, height: y1 - y0, solid: null, plates: plates.map((p) => ({ ...p, x1: p.x1 - cx, x2: p.x2 - cx, y1: p.y1 - cy, y2: p.y2 - cy })) };
  }
  if (!d.shape) return null;
  const tube = d.kind === "chs";
  const width = tube ? d.d : d.b;
  const height = tube ? d.d : d.h;
  if (!width || !height) return null;
  const outline = sectionOutline(d.shape, d.fabrication, d);
  return { width, height, solid: pathData([...outline.paths, ...outline.welds]), plates: [] };
}

/** A section drawn from its own dimensions. `scale` is px per mm; without it the section fits `fit` px. */
export function SectionShape({ section, scale, fit = 44 }: { section: DeformationFormState; scale?: number; fit?: number }) {
  const shape = sectionShape(section);
  if (!shape) return <span className="shape-none" style={{ width: fit, height: fit }} aria-hidden="true" />;
  const k = scale ?? fit / Math.max(shape.width, shape.height);
  return (
    <svg
      className="shape"
      width={shape.width * k + 2}
      height={shape.height * k + 2}
      viewBox={`${-shape.width / 2 - 1 / k} ${-shape.height / 2 - 1 / k} ${shape.width + 2 / k} ${shape.height + 2 / k}`}
      aria-hidden="true"
    >
      {shape.solid ? <path d={shape.solid} fillRule="evenodd" /> : null}
      {shape.plates.map((p, i) => <line key={i} x1={p.x1} y1={p.y1} x2={p.x2} y2={p.y2} strokeWidth={p.t} />)}
    </svg>
  );
}
