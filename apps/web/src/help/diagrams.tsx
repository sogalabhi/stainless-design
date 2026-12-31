import type { ReactNode } from "react";
import { renderSymbols } from "../components/Symbols";
import {
  acrossLine,
  alongLine,
  crestOutline,
  crests,
  halfSineBow,
  wallCells,
  project,
  type LocalBucklingSketch,
  type Pt,
} from "./localBuckling";

const arrow = "url(#dg-arrow)";

/** Hand-drawn sketches for the Help page. They explain ideas and are never to scale. */

const SUB = /_([\p{L}\p{N},]+)/u;

type Anchor = "start" | "middle" | "end";

/** SVG text where ε_y is drawn as ε with a real subscript. */
export function T({
  x,
  y,
  children,
  anchor = "middle",
  className = "dg-text",
}: {
  x: number;
  y: number;
  children: string;
  anchor?: Anchor;
  className?: string;
}) {
  const parts = children.split(SUB);
  return (
    <text x={x} y={y} textAnchor={anchor} className={className}>
      {parts.map((part, index) =>
        index % 2 === 1 ? (
          <tspan key={index} dy={4} fontSize="75%">
            {part}
          </tspan>
        ) : (
          <tspan key={index} dy={index > 0 ? -4 : 0}>
            {part}
          </tspan>
        ),
      )}
    </text>
  );
}

export function Figure({
  label,
  caption,
  width,
  height,
  children,
}: {
  label: string;
  caption: string;
  width: number;
  height: number;
  children: ReactNode;
}) {
  return (
    <figure className="diagram">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
        <title>{label}</title>
        {children}
      </svg>
      <figcaption>
        {renderSymbols(caption.replace(/\s*Not to scale\.?\s*$/, ""))} <span className="dg-tag">Concept, not to scale.</span>
      </figcaption>
    </figure>
  );
}

export function Axes({ x0, y0, x1, y1, xLabel, yLabel, yOffset = 52 }: { x0: number; y0: number; x1: number; y1: number; xLabel: string; yLabel: string; yOffset?: number }) {
  return (
    <g>
      <line x1={x0} y1={y0} x2={x1} y2={y0} className="dg-axis" markerEnd={arrow} />
      <line x1={x0} y1={y0} x2={x0} y2={y1} className="dg-axis" markerEnd={arrow} />
      <T x={x1} y={y0 + 34} anchor="end" className="dg-text dg-muted">{xLabel}</T>
      <text x={x0 - yOffset} y={(y0 + y1) / 2} textAnchor="middle" className="dg-text dg-muted" transform={`rotate(-90 ${x0 - yOffset} ${(y0 + y1) / 2})`}>
        {yLabel}
      </text>
    </g>
  );
}

/** B.4: the two lines of the CSM model on top of the real, rounded curve. */
export function CsmCurveDiagram() {
  return (
    <Figure
      label="The CSM stress-strain model: an elastic line up to yield, then a straight hardening line"
      caption="The CSM replaces the rounded curve of real stainless steel (dashed) with two straight lines. The hardening line is cut at the ductility cap C₁ε_u, and that is the largest strain the design may use. Not to scale."
      width={560}
      height={330}
    >
      <Axes x0={70} y0={280} x1={540} y1={20} xLabel="strain ε" yLabel="stress σ" />
      <path d="M 70 280 C 100 224, 134 168, 150 150 C 166 132, 300 92, 520 74" className="dg-real dg-dash" />
      <line x1={70} y1={280} x2={140} y2={150} className="dg-line dg-blue" />
      <line x1={140} y1={150} x2={480} y2={70} className="dg-line dg-blue" />
      <line x1={140} y1={150} x2={140} y2={280} className="dg-guide" />
      <line x1={340} y1={102} x2={340} y2={280} className="dg-guide" />
      <line x1={480} y1={70} x2={480} y2={280} className="dg-guide" />
      <line x1={70} y1={150} x2={140} y2={150} className="dg-guide" />
      <line x1={70} y1={102} x2={340} y2={102} className="dg-guide" />
      <line x1={70} y1={70} x2={480} y2={70} className="dg-guide" />
      <circle cx={140} cy={150} r={5} className="dg-dot dg-blue-fill" />
      <circle cx={340} cy={102} r={6} className="dg-dot dg-orange-fill" />
      <circle cx={480} cy={70} r={5} className="dg-dot dg-blue-fill" />
      <T x={140} y={300}>ε_y</T>
      <T x={340} y={300}>C₁ε_u</T>
      <T x={480} y={300}>C₂ε_u</T>
      <T x={62} y={154} anchor="end">f_y</T>
      <T x={62} y={106} anchor="end">σ(C₁ε_u)</T>
      <T x={62} y={74} anchor="end">f_u</T>
      <T x={106} y={240} anchor="start" className="dg-text dg-blue-text">slope E</T>
      <T x={236} y={146} anchor="middle" className="dg-text dg-blue-text">slope E_sh</T>
      <T x={346} y={126} anchor="start" className="dg-text dg-orange-text">design limit</T>
      <T x={500} y={98} anchor="middle" className="dg-text dg-muted">real curve</T>
    </Figure>
  );
}

/** Why the method exists: the classic model stops at f_y, the CSM credits the hardening. */
export function CompareCurvesDiagram() {
  return (
    <Figure
      label="Classic elastic-plastic model compared with the CSM model"
      caption="Both models are the same up to yield. After that, the classic model stays flat at f_y and the CSM model keeps rising. The hatched area is strength that stainless steel really has and a stocky section can use, and the classic model leaves it unused. Not to scale."
      width={560}
      height={300}
    >
      <Axes x0={70} y0={260} x1={540} y1={20} xLabel="strain ε" yLabel="stress σ" />
      <polygon points="140,140 400,140 400,84" className="dg-gap" />
      <line x1={70} y1={260} x2={140} y2={140} className="dg-line dg-grey" />
      <line x1={140} y1={140} x2={520} y2={140} className="dg-line dg-grey" />
      <line x1={140} y1={140} x2={400} y2={84} className="dg-line dg-blue" />
      <line x1={400} y1={84} x2={400} y2={260} className="dg-guide" />
      <circle cx={400} cy={84} r={6} className="dg-dot dg-orange-fill" />
      <T x={62} y={144} anchor="end">f_y</T>
      <T x={140} y={282}>ε_y</T>
      <T x={400} y={282}>ε_csm</T>
      <T x={526} y={162} anchor="end" className="dg-text dg-muted">classic: flat after yield</T>
      <T x={300} y={78} anchor="end" className="dg-text dg-blue-text">CSM: keeps hardening</T>
      <T x={330} y={126} anchor="middle" className="dg-text dg-gap-text">extra strength</T>
      <T x={408} y={74} anchor="start" className="dg-text dg-orange-text">f_csm</T>
    </Figure>
  );
}

/** B.5.2: a plate in compression, its edges, width and thickness. */
export function PlateDiagram() {
  return (
    <Figure
      label="A flat plate loaded in compression, with its flat width and thickness"
      caption="Left: the plate seen from the front with compression σ along its length. The small hatches mark the held long edges, which set k_σ. Right: a cut across the plate, showing the buckled shape (dashed) that gives σ_cr,p. Not to scale."
      width={560}
      height={290}
    >
      <rect x={90} y={80} width={190} height={120} className="dg-plate" />
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <g key={i}>
          <line x1={84} y1={86 + i * 20} x2={90} y2={92 + i * 20} className="dg-guide" />
          <line x1={280} y1={86 + i * 20} x2={286} y2={92 + i * 20} className="dg-guide" />
        </g>
      ))}
      <line x1={140} y1={40} x2={140} y2={76} className="dg-line dg-load" markerEnd={arrow} />
      <line x1={230} y1={40} x2={230} y2={76} className="dg-line dg-load" markerEnd={arrow} />
      <line x1={140} y1={240} x2={140} y2={204} className="dg-line dg-load" markerEnd={arrow} />
      <line x1={230} y1={240} x2={230} y2={204} className="dg-line dg-load" markerEnd={arrow} />
      <T x={185} y={32} className="dg-text dg-load-text">compression σ</T>
      <line x1={90} y1={262} x2={280} y2={262} className="dg-dim" markerStart={arrow} markerEnd={arrow} />
      <T x={185} y={280}>b̄ (flat width)</T>

      <line x1={330} y1={150} x2={530} y2={150} className="dg-guide" />
      <path d="M 330 150 C 380 92, 480 92, 530 150" className="dg-real dg-dash" />
      <polygon points="330,160 322,172 338,172" className="dg-box" />
      <polygon points="530,160 522,172 538,172" className="dg-box" />
      <rect x={330} y={150} width={200} height={10} className="dg-plate" />
      <line x1={542} y1={134} x2={542} y2={150} className="dg-dim" markerEnd={arrow} />
      <line x1={542} y1={176} x2={542} y2={160} className="dg-dim" markerEnd={arrow} />
      <T x={550} y={159} anchor="start">t</T>
      <T x={430} y={86} className="dg-text dg-muted">buckled shape</T>
      <T x={430} y={230} className="dg-text dg-muted">section across the plate</T>
    </Figure>
  );
}

/** B.5.2: a circular tube and a plated section whose most slender plate governs. */
export function SectionDiagram() {
  return (
    <Figure
      label="A circular hollow section and a plated I-section"
      caption="Left: a circular hollow section is described by its diameter d and wall thickness t. Right: a plated section is split into plates. The most slender plate buckles first, so its stress is used as σ_cr,cs. Not to scale."
      width={560}
      height={290}
    >
      <circle cx={130} cy={140} r={80} className="dg-plate" />
      <circle cx={130} cy={140} r={64} className="dg-hole" />
      <line x1={50} y1={250} x2={210} y2={250} className="dg-dim" markerStart={arrow} markerEnd={arrow} />
      <T x={130} y={272}>d (outer diameter)</T>
      <line x1={194} y1={140} x2={210} y2={140} className="dg-dim" markerStart={arrow} markerEnd={arrow} />
      <T x={218} y={144} anchor="start">t</T>

      <rect x={330} y={50} width={160} height={14} className="dg-plate" />
      <rect x={330} y={216} width={160} height={14} className="dg-plate" />
      <rect x={407} y={64} width={6} height={152} className="dg-plate dg-plate-governing" />
      <T x={410} y={40}>flange</T>
      <T x={410} y={252}>flange</T>
      <T x={430} y={146} anchor="start" className="dg-text dg-orange-text">web: most slender</T>
      <T x={430} y={164} anchor="start" className="dg-text dg-orange-text">governs σ_cr,cs</T>
    </Figure>
  );
}

/** B.5.1: the base curve with its three zones and the cap. */
export function BaseCurveDiagram() {
  return (
    <Figure
      label="The base curve: strain limit against slenderness, with stocky, slender and not-allowed zones"
      caption="Read your section's slenderness along the bottom and go up to the curve. A stocky section is capped (the flat part), a slender one follows the falling curve, and beyond the upper limit the method does not apply. Not to scale."
      width={560}
      height={330}
    >
      <rect x={70} y={20} width={160} height={260} className="dg-zone dg-zone-stocky" />
      <rect x={230} y={20} width={170} height={260} className="dg-zone dg-zone-slender" />
      <rect x={400} y={20} width={140} height={260} className="dg-zone dg-zone-bad" />
      <Axes x0={70} y0={280} x1={540} y1={20} xLabel="slenderness λ_cs" yLabel="strain limit ε_csm / ε_y" />
      <line x1={70} y1={180} x2={540} y2={180} className="dg-guide" />
      <T x={64} y={184} anchor="end">1</T>
      <path d="M 100 30 C 125 90, 175 150, 230 180" className="dg-real dg-dash" />
      <path d="M 90 78 L 128 78 C 148 112, 190 156, 230 180 C 290 200, 350 214, 400 222" className="dg-line dg-blue" />
      <line x1={70} y1={78} x2={128} y2={78} className="dg-guide" />
      <T x={64} y={82} anchor="end">cap</T>
      <T x={150} y={66} anchor="start" className="dg-text dg-orange-text">cap: min(Ω, C₁ε_u/ε_y)</T>
      <circle cx={320} cy={204} r={7} className="dg-dot dg-orange-fill" />
      <T x={328} y={194} anchor="start" className="dg-text dg-orange-text">your section</T>
      <T x={150} y={300}>stocky</T>
      <T x={315} y={300}>slender</T>
      <T x={470} y={300}>not allowed</T>
      <T x={186} y={108} anchor="start" className="dg-text dg-muted">raw formula (dashed)</T>
      <T x={186} y={124} anchor="start" className="dg-text dg-muted">is cut by the cap</T>
    </Figure>
  );
}

/** B.6.1: a member in tension and where its design point sits on the curve. */
export function TensionDiagram() {
  return (
    <Figure
      label="A member in tension and the point on the stress-strain curve used for its design"
      caption="Left: the member with area A and force N. Right: the design strain ε_csm,t is the smaller of 15ε_y and C₁ε_u, and the stress read from the hardening line there is f_csm,t. Not to scale."
      width={560}
      height={290}
    >
      <rect x={44} y={110} width={150} height={44} className="dg-plate" />
      <line x1={42} y1={132} x2={6} y2={132} className="dg-line dg-pull" markerEnd={arrow} />
      <line x1={196} y1={132} x2={232} y2={132} className="dg-line dg-pull" markerEnd={arrow} />
      <T x={16} y={104} className="dg-text dg-pull-text">N</T>
      <T x={222} y={104} className="dg-text dg-pull-text">N</T>
      <line x1={119} y1={96} x2={119} y2={168} className="dg-guide dg-dash" />
      <T x={119} y={190}>area A</T>
      <T x={119} y={220} className="dg-text dg-muted">resistance N_csm,t,Rd = A f_csm,t / γ_M0</T>

      <Axes x0={320} y0={250} x1={540} y1={30} xLabel="strain ε" yLabel="stress σ" yOffset={68} />
      <line x1={320} y1={250} x2={350} y2={170} className="dg-line dg-blue" />
      <line x1={350} y1={170} x2={500} y2={80} className="dg-line dg-blue" />
      <line x1={320} y1={170} x2={350} y2={170} className="dg-guide" />
      <line x1={320} y1={122} x2={430} y2={122} className="dg-guide" />
      <line x1={430} y1={122} x2={430} y2={250} className="dg-guide" />
      <line x1={470} y1={98} x2={470} y2={250} className="dg-guide dg-dash" />
      <circle cx={430} cy={122} r={6} className="dg-dot dg-orange-fill" />
      <T x={312} y={174} anchor="end">f_y</T>
      <T x={312} y={126} anchor="end">f_csm,t</T>
      <T x={350} y={270}>ε_y</T>
      <T x={430} y={270}>15ε_y</T>
      <T x={478} y={270}>C₁ε_u</T>
      <T x={538} y={206} anchor="end" className="dg-text dg-orange-text">design point ε_csm,t:</T>
      <T x={538} y={224} anchor="end" className="dg-text dg-orange-text">the smaller of the two</T>
    </Figure>
  );
}

/** B.6.2: a member in compression and the two branches of the resistance curve. */
export function CompressionDiagram() {
  return (
    <Figure
      label="A member in compression and the compression resistance against slenderness, with Formula B.16 for stocky sections and Formula B.15 for slender ones"
      caption="Left: the member with area A and force N. Right: for a stocky section the strain limit is above ε_y and Formula B.16 uses the hardened stress f_csm. Where ε_csm/ε_y falls to 1.0 the curve changes to Formula B.15, which scales the yield resistance by the ratio. The two meet there with no jump. Not to scale."
      width={560}
      height={290}
    >
      <rect x={44} y={90} width={150} height={44} className="dg-plate" />
      <line x1={6} y1={112} x2={42} y2={112} className="dg-line dg-load" markerEnd={arrow} />
      <line x1={232} y1={112} x2={196} y2={112} className="dg-line dg-load" markerEnd={arrow} />
      <T x={16} y={104} className="dg-text dg-load-text">N</T>
      <T x={222} y={104} className="dg-text dg-load-text">N</T>
      <line x1={119} y1={76} x2={119} y2={148} className="dg-guide dg-dash" />
      <T x={119} y={172}>area A</T>
      <T x={119} y={202} className="dg-text dg-muted">resistance N_csm,Rd</T>

      <Axes x0={320} y0={250} x1={540} y1={30} xLabel="slenderness λ" yLabel="N_csm,Rd / (A f_y / γ_M0)" yOffset={68} />
      <line x1={320} y1={74} x2={360} y2={74} className="dg-line dg-blue" />
      <path d="M 360 74 C 375 115, 390 134, 420 140" className="dg-line dg-blue" />
      <path d="M 420 140 C 440 165, 470 195, 510 212" className="dg-line dg-blue dg-dash" />
      <line x1={320} y1={140} x2={420} y2={140} className="dg-guide" />
      <line x1={420} y1={140} x2={420} y2={250} className="dg-guide" />
      <circle cx={420} cy={140} r={6} className="dg-dot dg-orange-fill" />
      <T x={312} y={144} anchor="end">1</T>
      <T x={340} y={64} className="dg-text dg-muted">cap</T>
      <T x={390} y={98} anchor="start" className="dg-text dg-blue-text">B.16, with f_csm</T>
      <T x={468} y={222} anchor="start" className="dg-text dg-blue-text">B.15</T>
      <T x={428} y={132} anchor="start" className="dg-text dg-orange-text">ε_csm/ε_y = 1</T>
    </Figure>
  );
}

/** B.6.3.2: an I-section in bending and the resistance against the strain limit ratio. */
export function BendingDiagram() {
  return (
    <Figure
      label="An I-section bent about its major axis, and the bending resistance against the strain limit ratio, with Formula B.19 below 1.0 and Formula B.20 from 1.0"
      caption="Left: the section bends about the axis y-y, which is where W_el and W_pl are measured. Right: below ε_csm/ε_y = 1 Formula B.19 rises in a straight line up to M_el = W_el f_y / γ_M0. From 1.0 Formula B.20 continues from the same point, passes the plastic moment M_pl for a stocky section, and rises more slowly. α sets how fast. Not to scale."
      width={560}
      height={290}
    >
      <rect x={50} y={80} width={90} height={14} className="dg-plate" />
      <rect x={90} y={94} width={10} height={90} className="dg-plate" />
      <rect x={50} y={184} width={90} height={14} className="dg-plate" />
      <line x1={24} y1={139} x2={172} y2={139} className="dg-guide dg-dash" />
      <T x={18} y={143} anchor="end" className="dg-text dg-muted">y</T>
      <T x={178} y={143} anchor="start" className="dg-text dg-muted">y</T>
      {/* the moment as a turn about the y-y axis, seen in perspective at its end */}
      <path d="M 153 126.9 A 6 14 0 1 1 150.8 146" className="dg-line dg-load" strokeWidth={2} markerEnd={arrow} />
      <T x={164} y={120} anchor="start" className="dg-text dg-load-text">M</T>
      <T x={95} y={72} className="dg-text dg-load-text">compression</T>
      <T x={95} y={216} className="dg-text dg-pull-text">tension</T>
      <T x={95} y={238} className="dg-text dg-muted">W_el, W_pl about y-y</T>
      <T x={95} y={258} className="dg-text dg-muted">resistance M_csm,c,Rd</T>

      <Axes x0={300} y0={250} x1={540} y1={30} xLabel="strain limit ε_csm/ε_y" yLabel="M_csm,c,Rd" yOffset={50} />
      <line x1={300} y1={250} x2={370} y2={150} className="dg-line dg-blue dg-dash" />
      <path d="M 370 150 C 410 130, 440 104, 520 88" className="dg-line dg-blue" />
      <line x1={300} y1={150} x2={370} y2={150} className="dg-guide" />
      <line x1={370} y1={150} x2={370} y2={250} className="dg-guide" />
      <line x1={300} y1={110} x2={540} y2={110} className="dg-guide dg-dash" />
      <circle cx={370} cy={150} r={6} className="dg-dot dg-orange-fill" />
      <T x={292} y={154} anchor="end">M_el</T>
      <T x={292} y={114} anchor="end">M_pl</T>
      <T x={370} y={270}>1</T>
      <T x={338} y={236} anchor="start" className="dg-text dg-blue-text">B.19</T>
      <T x={480} y={82} anchor="start" className="dg-text dg-blue-text">B.20</T>
      <T x={378} y={142} anchor="start" className="dg-text dg-orange-text">ε_csm/ε_y = 1</T>
    </Figure>
  );
}

/** How the three modules feed each other. */
export function WorkflowDiagram() {
  const box = (x: number, y: number, w: number, title: string, line: string, built: boolean) => (
    <g>
      <rect x={x} y={y} width={w} height={64} className={built ? "dg-box dg-box-built" : "dg-box"} />
      <T x={x + w / 2} y={y + 26} className="dg-text dg-strong">{title}</T>
      <T x={x + w / 2} y={y + 46} className="dg-text dg-muted">{line}</T>
    </g>
  );
  const link = (x1: number, x2: number, y: number) => (
    <line x1={x1} y1={y} x2={x2} y2={y} className="dg-line dg-grey" markerEnd={arrow} />
  );
  return (
    <Figure
      label="How the three modules connect"
      caption="Tension needs no slenderness (a tension member does not buckle), so it goes straight from the material curve to the resistance. Resistances that involve buckling start from the section's slenderness and read the stress at ε_csm from the same material curve. "
      width={560}
      height={250}
    >
      <T x={20} y={22} anchor="start" className="dg-text dg-muted">Tension</T>
      {box(20, 34, 150, "B.4 Material", "curve, ε_y, C₁ε_u, E_sh", true)}
      {link(172, 198, 66)}
      {box(200, 34, 160, "B.14 strain limit", "min{15 ; C₁ε_u/ε_y}", true)}
      {link(362, 388, 66)}
      {box(390, 34, 150, "B.12 / B.13", "f_csm,t and N_csm,t,Rd", true)}

      <T x={20} y={142} anchor="start" className="dg-text dg-muted">Compression (B.6.2) and bending (B.6.3.2)</T>
      {box(20, 154, 126, "B.5.2", "slenderness λ_cs", true)}
      {link(148, 164, 186)}
      {box(166, 154, 134, "B.5.1", "curve and cap Ω", true)}
      {link(302, 318, 186)}
      {box(320, 154, 104, "B.4", "stress at ε_csm", true)}
      {link(426, 442, 186)}
      {box(444, 154, 96, "B.6.2, B.6.3", "resistance", true)}
    </Figure>
  );
}

/** Why stepped classes lose strength at boundaries and a continuous method does not. */
export function ClassesDiagram() {
  return (
    <Figure
      label="Section capacity against slenderness: stepped classes compared with a continuous curve"
      caption="A class-based method gives every class 1 and class 2 section the plastic moment M_pl and every class 3 section the elastic moment M_el, so the capacity drops in a step at the class 2 to class 3 limit; a class 4 section gets an effective section, which falls with slenderness. A continuous method gives each section its own value, so two nearly identical sections get nearly identical capacities, and stocky stainless sections are credited for strain hardening. Not to scale."
      width={560}
      height={310}
    >
      <Axes x0={70} y0={260} x1={540} y1={20} xLabel="section slenderness" yLabel="section capacity" />
      <line x1={70} y1={130} x2={540} y2={130} className="dg-guide dg-dash" />
      <line x1={70} y1={178} x2={540} y2={178} className="dg-guide dg-dash" />
      <T x={62} y={134} anchor="end">M_pl</T>
      <T x={62} y={182} anchor="end">M_el</T>
      {[200, 300, 410].map((x) => (
        <line key={x} x1={x} y1={114} x2={x} y2={260} className="dg-guide" />
      ))}
      <path d="M 70 130 L 300 130 L 300 178 L 410 178 C 440 194, 480 218, 520 234" className="dg-line dg-grey" fill="none" />
      <path d="M 70 62 C 140 70, 190 105, 240 132 C 300 162, 360 172, 410 178 C 450 186, 490 212, 520 228" className="dg-line dg-blue" />
      <T x={135} y={124} className="dg-text dg-muted">class 1</T>
      <T x={250} y={124} className="dg-text dg-muted">class 2</T>
      <T x={355} y={196} className="dg-text dg-muted">class 3</T>
      <T x={470} y={250} className="dg-text dg-muted">class 4</T>
      <T x={150} y={60} anchor="start" className="dg-text dg-blue-text">continuous (CSM): above yield when stocky</T>
      <T x={536} y={108} anchor="end" className="dg-text dg-muted">steps: same value inside a class</T>
    </Figure>
  );
}


/** The short tube of the local buckling sketch: three half waves along it, each about as long as a wall is wide. */
export const LOCAL_STUB: LocalBucklingSketch = { b: 40, length: 126, waves: 3, amplitude: 6, origin: [252, 196] };

/** The three things that can end a member's capacity, drawn side by side. */
export function FailureKindsDiagram() {
  const load = (x: number, y0: number, y1: number) => (
    <line x1={x} y1={y0} x2={x} y2={y1} className="dg-line dg-load" markerEnd={arrow} />
  );
  // a pin on a triangle, the base hatched: the support of a column or a beam
  const pin = (x: number, y: number) => (
    <g>
      <polygon points={`${x},${y} ${x - 9},${y + 14} ${x + 9},${y + 14}`} className="dg-box" />
      <line x1={x - 14} y1={y + 14} x2={x + 14} y2={y + 14} className="dg-dim" />
      {[-10, -3, 4, 11].map((d) => (
        <line key={d} x1={x + d} y1={y + 14} x2={x + d - 5} y2={y + 20} className="dg-guide" />
      ))}
    </g>
  );
  const s = LOCAL_STUB;
  const top = (u: number, v: number) => project(s, u, v, s.length);
  const base = (u: number, v: number) => project(s, u, v, 0);
  const pts = (list: Pt[]) => list.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  // the half wave between two nodes along the member, dimensioned on the left corner
  const node1 = project(s, 0, s.b, s.length / s.waves);
  const node2 = project(s, 0, s.b, (2 * s.length) / s.waves);
  const dimX = node1[0] - 12;
  return (
    <Figure
      label="Overall buckling, local buckling and plastic bending"
      caption="Left: overall buckling, the whole member bows sideways in one half wave over its length L between the pinned ends. Middle: local buckling of a short tube in compression: each thin wall wrinkles in short half waves about as long as the wall is wide (≈ b), out on one wall and in on the next, while the corners and the member axis stay straight; the small square is the section at a crest. Right: plastic bending, the steel yields through the whole depth at mid-span, the stress is f_y on both sides of the plastic neutral axis (PNA, equal areas), and the rotation gathers at that hinge. Not to scale."
      width={560}
      height={310}
    >
      {/* overall buckling: a pinned column, the load on top, one half sine wave over L */}
      {load(95, 8, 34)}
      <T x={106} y={22} anchor="start" className="dg-text dg-load-text">N</T>
      <line x1={84} y1={34} x2={84} y2={54} className="dg-dim" />
      <line x1={106} y1={34} x2={106} y2={54} className="dg-dim" />
      <line x1={95} y1={44} x2={95} y2={236} className="dg-guide dg-dash" />
      <path d={halfSineBow(95, 44, 236, 30)} className="dg-line dg-blue" />
      <circle cx={95} cy={44} r={4} className="dg-hole" />
      <circle cx={95} cy={236} r={4} className="dg-hole" />
      {pin(95, 240)}
      <line x1={50} y1={44} x2={50} y2={236} className="dg-dim" markerStart={arrow} markerEnd={arrow} />
      <T x={44} y={144} anchor="end">L</T>
      <T x={95} y={282} className="dg-text dg-strong">Overall buckling</T>
      <T x={95} y={300} className="dg-text dg-muted">the whole member bows</T>

      {/* local buckling: a short tube in compression, the walls wrinkled, the corners and the axis straight.
          Light panels bulge out, darker ones bow in; the node lines between them do not move. */}
      {(["A", "B"] as const).map((wall) =>
        wallCells(s, wall).map((cell, k) => (
          <polygon
            key={`${wall}${k}`}
            points={pts(cell.points)}
            style={{ fill: cell.sense > 0 ? "var(--color-neutral-100)" : "var(--color-neutral-300)", stroke: "var(--color-neutral-400)", strokeWidth: 0.8 }}
          />
        )),
      )}
      <path d={alongLine(s, "A", s.b / 2)} className="dg-real" style={{ stroke: "var(--color-text)" }} />
      <path d={alongLine(s, "B", s.b / 2)} className="dg-real" style={{ stroke: "var(--color-text)" }} />
      {crests(s).map((c) => (
        <g key={c}>
          <path d={acrossLine(s, "A", c)} className="dg-real" style={{ stroke: "var(--color-text)" }} />
          <path d={acrossLine(s, "B", c)} className="dg-real" style={{ stroke: "var(--color-text)" }} />
        </g>
      ))}
      <polygon points={pts([top(0, 0), top(s.b, 0), top(s.b, s.b), top(0, s.b)])} className="dg-plate" />
      {/* the corners: the held edges of the walls, straight */}
      <polyline points={pts([base(s.b, 0), top(s.b, 0)])} className="dg-line dg-blue" strokeWidth={1.6} />
      <polyline points={pts([base(s.b, s.b), top(s.b, s.b)])} className="dg-line dg-blue" strokeWidth={1.6} />
      <polyline points={pts([base(0, s.b), top(0, s.b)])} className="dg-line dg-blue" strokeWidth={1.6} />
      <polyline points={pts([base(s.b, 0), base(s.b, s.b), base(0, s.b)])} className="dg-line dg-blue" strokeWidth={1.6} />
      {[-14, 0, 14].map((d) => {
        const [x, y] = top(s.b / 2, s.b / 2);
        return <line key={d} x1={x + d} y1={y - 40} x2={x + d} y2={y - 2} className="dg-line dg-load" markerEnd={arrow} />;
      })}
      {([base(s.b, s.b * 0.3), base(s.b, s.b), base(s.b * 0.3, s.b)] as Pt[]).map(([x, y]) => (
        <line key={x} x1={x} y1={y + 24} x2={x} y2={y + 3} className="dg-line dg-load" markerEnd={arrow} />
      ))}
      <line x1={dimX} y1={node1[1]} x2={dimX} y2={node2[1]} className="dg-dim" markerStart={arrow} markerEnd={arrow} />
      <line x1={dimX - 4} y1={node1[1]} x2={node1[0] - 2} y2={node1[1]} className="dg-guide" />
      <line x1={dimX - 4} y1={node2[1]} x2={node2[0] - 2} y2={node2[1]} className="dg-guide" />
      <T x={dimX - 5} y={(node1[1] + node2[1]) / 2 + 4} anchor="end">≈ b</T>
      <T x={top(s.b, s.b / 2)[0] + 16} y={top(s.b, s.b / 2)[1] + 2} anchor="start">b</T>
      <rect x={322} y={128} width={36} height={36} className="dg-guide dg-dash" />
      <path d={crestOutline(340, 146, 36, 6)} className="dg-real" style={{ stroke: "var(--color-text)", strokeWidth: 1.6 }} />
      <T x={340} y={190} className="dg-text dg-muted">at a crest</T>
      <T x={262} y={282} className="dg-text dg-strong">Local buckling</T>
      <T x={262} y={300} className="dg-text dg-muted">a thin wall wrinkles</T>

      {/* plastic bending: the collapse mechanism, the hinge at mid-span, and the stress block there */}
      <path d="M 404 112 L 470 132 L 536 112" className="dg-line dg-blue" />
      <line x1={404} y1={112} x2={536} y2={112} className="dg-guide dg-dash" />
      {load(470, 70, 124)}
      <circle cx={470} cy={132} r={6} className="dg-dot dg-orange-fill" />
      {pin(404, 112)}
      <g>
        <polygon points="536,112 527,126 545,126" className="dg-box" />
        <line x1={524} y1={131} x2={548} y2={131} className="dg-dim" />
      </g>
      <line x1={470} y1={144} x2={470} y2={244} className="dg-axis" />
      <rect x={442} y={170} width={28} height={36} className="dg-comp-block" />
      <rect x={470} y={206} width={28} height={36} className="dg-tens-block" />
      <line x1={432} y1={206} x2={508} y2={206} className="dg-axisline" />
      <T x={512} y={210} anchor="start" className="dg-text dg-accent-text">PNA</T>
      <T x={456} y={164} className="dg-text dg-load-text">f_y</T>
      <T x={484} y={258} className="dg-text dg-pull-text">f_y</T>
      <T x={512} y={176} anchor="start" className="dg-text dg-muted">at the</T>
      <T x={512} y={192} anchor="start" className="dg-text dg-muted">hinge</T>
      <T x={470} y={282} className="dg-text dg-strong">Plastic bending</T>
      <T x={470} y={300} className="dg-text dg-muted">yielding forms a hinge</T>
    </Figure>
  );
}

/** Moment against rotation: IS 800 classes as separate curves, the CSM as one continuous one. */
export function MomentRotationDiagram() {
  return (
    <Figure
      label="Moment against rotation for the four IS 800 classes and for a continuous CSM curve"
      caption="Each grey curve is a class: class 1 holds the plastic moment M_pl through a long rotation, class 2 reaches it and falls soon, class 3 reaches only the elastic moment M_el, class 4 buckles before it. The dark curve is a stainless section under the CSM: one continuous curve, rising above M_pl, and each section stops at its own point where local buckling ends it. Not to scale."
      width={560}
      height={320}
    >
      <Axes x0={70} y0={280} x1={540} y1={20} xLabel="rotation" yLabel="moment" />
      <line x1={70} y1={118} x2={500} y2={118} className="dg-guide dg-dash" />
      <line x1={70} y1={158} x2={500} y2={158} className="dg-guide dg-dash" />
      <T x={62} y={122} anchor="end">M_pl</T>
      <T x={62} y={162} anchor="end">M_el</T>
      <path d="M 70 280 L 130 158 C 150 130, 170 118, 200 118 L 380 118 C 410 120, 430 140, 450 190" className="dg-line dg-grey" />
      <path d="M 70 280 L 130 158 C 150 130, 170 118, 200 118 L 250 118 C 280 122, 300 150, 320 205" className="dg-line dg-grey" />
      <path d="M 70 280 L 130 158 L 150 158 C 175 160, 190 185, 200 225" className="dg-line dg-grey" />
      <path d="M 70 280 L 112 196 C 125 194, 135 210, 140 245" className="dg-line dg-grey" />
      <T x={456} y={196} anchor="start" className="dg-text dg-muted">class 1</T>
      <T x={326} y={210} anchor="start" className="dg-text dg-muted">class 2</T>
      <T x={206} y={232} anchor="start" className="dg-text dg-muted">class 3</T>
      <T x={146} y={252} anchor="start" className="dg-text dg-muted">class 4</T>
      <path d="M 70 280 L 130 158 C 160 112, 220 78, 380 62" className="dg-line dg-blue" />
      <line x1={70} y1={158} x2={130} y2={158} className="dg-guide" />
      <circle cx={118} cy={182} r={6} className="dg-dot dg-blue-fill" />
      <circle cx={159} cy={126} r={6} className="dg-dot dg-blue-fill" />
      <circle cx={380} cy={62} r={6} className="dg-dot dg-orange-fill" />
      <T x={126} y={192} anchor="start" className="dg-text dg-blue-text">slender</T>
      <T x={170} y={146} anchor="start" className="dg-text dg-blue-text">less stocky</T>
      <T x={374} y={50} anchor="end" className="dg-text dg-orange-text">stocky: above M_pl</T>
    </Figure>
  );
}

/** B.6.3.3: where the neutral axis sits for a section that is not symmetric, with the plastic and the CSM stress blocks. */
export function NeutralAxisShiftDiagram() {
  return (
    <Figure
      label="A T-section in bending with its plastic neutral axis and the lower CSM neutral axis, and the two stress blocks"
      caption="Left: a T-section bent about its horizontal axis, flange in compression. The plastic block holds f_y on both sides, so its neutral axis splits the area in two equal halves. In the CSM block the stress goes on rising above f_y (hatched), and the tension side, which is more strained, carries more force per area, so the axis that balances the forces moves from the plastic axis toward the tension side. It stays between the plastic axis and the elastic axis (thin dashed), as B.6.3.3(3) has it. The positions are drawn from equilibrium of a schematic material. Not to scale."
      width={560}
      height={256}
    >
      <T x={60} y={22} className="dg-text dg-strong">Section</T>
      <T x={250} y={22} className="dg-text dg-strong">Plastic stress block</T>
      <T x={445} y={22} className="dg-text dg-strong">CSM stress block</T>

      <rect x={10} y={50} width={100} height={14} className="dg-plate" />
      <rect x={55} y={64} width={10} height={136} className="dg-plate" />
      <line x1={4} y1={64} x2={120} y2={64} className="dg-guide dg-dash" />
      <line x1={4} y1={76.5} x2={120} y2={76.5} className="dg-axisline" />
      <line x1={4} y1={94} x2={120} y2={94} className="dg-guide dg-dash" />
      <T x={124} y={61} anchor="start" className="dg-text dg-muted">plastic axis</T>
      <T x={124} y={90} anchor="start" className="dg-text dg-accent-text">CSM axis</T>
      <T x={124} y={108} anchor="start" className="dg-text dg-muted">elastic axis</T>

      <line x1={250} y1={44} x2={250} y2={206} className="dg-axis" />
      <rect x={210} y={50} width={40} height={14} className="dg-comp-block" />
      <rect x={250} y={64} width={40} height={136} className="dg-tens-block" />
      <line x1={196} y1={64} x2={304} y2={64} className="dg-guide dg-dash" />
      <T x={218} y={44} className="dg-text dg-load-text">f_y</T>
      <T x={282} y={216} className="dg-text dg-pull-text">f_y</T>

      <line x1={445} y1={44} x2={445} y2={206} className="dg-axis" />
      <line x1={405} y1={44} x2={405} y2={206} className="dg-guide dg-dash" />
      <line x1={485} y1={44} x2={485} y2={206} className="dg-guide dg-dash" />
      {/* equilibrium of the block over the T drawn (flange 100 x 14, web 10 x 136), strain 3 f_y/E at the top,
          hardening 0.05 f_y per f_y/E of strain: the axis at 76.5, the yield fibres 8.8 either side of it */}
      <polygon points="445,76.5 405,67.7 401,50 445,50" className="dg-comp-block" />
      <polygon points="405,67.7 401,50 405,50" className="dg-hatched" />
      <polygon points="445,76.5 485,85.3 511,200 445,200" className="dg-tens-block" />
      <polygon points="485,85.3 511,200 485,200" className="dg-hatched" />
      <line x1={392} y1={76.5} x2={528} y2={76.5} className="dg-axisline" />
      <T x={405} y={216} className="dg-text dg-load-text">f_y</T>
      <T x={485} y={216} className="dg-text dg-pull-text">f_y</T>
      <T x={445} y={238} className="dg-text dg-muted">hatched: strength above f_y</T>
      <T x={250} y={238} className="dg-text dg-muted">flat at f_y</T>
      <T x={4} y={238} anchor="start" className="dg-text dg-muted">flange in compression</T>
    </Figure>
  );
}

export const DIAGRAMS: Record<string, () => ReactNode> = {
  csm_curve: CsmCurveDiagram,
  plate: PlateDiagram,
  section: SectionDiagram,
  base_curve: BaseCurveDiagram,
  tension: TensionDiagram,
  compression: CompressionDiagram,
  bending: BendingDiagram,
};

/** Arrow heads shared by every sketch. Render it once on the page, outside any hidden section. */
export function DiagramDefs() {
  return (
    <svg width={0} height={0} className="dg-defs" aria-hidden="true" focusable="false">
      <defs>
        <pattern id="dg-hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <line x1="0" y1="0" x2="0" y2="5" className="dg-hatch-line" />
        </pattern>
        <marker id="dg-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
          <path d="M 0 0 L 10 5 L 0 10 z" className="dg-arrow-head" />
        </marker>
      </defs>
    </svg>
  );
}
