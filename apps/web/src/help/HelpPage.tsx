import { useState } from "react";
import { Sym } from "../components/Symbols";
import { TopBar } from "../workspace/TopBar";
import { BucklingBending } from "./BucklingBending";
import { CompareCurvesDiagram, DiagramDefs, WorkflowDiagram } from "./diagrams";
import { Modules } from "./Modules";
import { SignConvention } from "./SignConvention";
import { SymbolsBrowser } from "./SymbolsBrowser";
import { WhyNotIs800 } from "./WhyNotIs800";

type Topic = "overview" | "workspace" | "buckling" | "is800" | "modules" | "signs" | "symbols" | "notbuilt";

const TOPICS: { id: Topic; label: string }[] = [
  { id: "overview", label: "What the CSM is" },
  { id: "workspace", label: "Using the workspace" },
  { id: "buckling", label: "Buckling and bending" },
  { id: "is800", label: "Why not IS 800" },
  { id: "modules", label: "Modules" },
  { id: "signs", label: "Sign convention" },
  { id: "symbols", label: "Symbols" },
  { id: "notbuilt", label: "What is not built" },
];

function Overview() {
  return (
    <div className="help-stack">
      <section className="help-card" aria-labelledby="ov-what">
        <h2 id="ov-what">What the Continuous Strength Method is</h2>
        <p>
          Stainless steel does not have a sharp yield point. Its stress-strain curve is rounded, and after yielding it keeps
          gaining a lot of strength before it fails. The Continuous Strength Method (CSM), Annex B of EN 1993-1-4:2025, is a
          way of using that extra strength in a design check, instead of stopping at the yield stress <Sym text="f_y" />.
        </p>
        <CompareCurvesDiagram />
      </section>

      <section className="help-card" aria-labelledby="ov-steps">
        <h2 id="ov-steps">The idea in four steps</h2>
        <ol className="plain">
          <li>
            <strong>Describe the material</strong> with a simple two-line curve (B.4).
          </li>
          <li>
            <strong>Measure how slender the section is:</strong> how easily its plates buckle (B.5.2).
          </li>
          <li>
            <strong>Read how much strain it can reach</strong> before it buckles locally, from a base curve (B.5.1). A stocky
            section reaches a lot, a slender one very little.
          </li>
          <li>
            <strong>Read the stress at that strain</strong> from the material curve and turn it into a resistance (B.6).
          </li>
        </ol>
        <WorkflowDiagram />
      </section>
    </div>
  );
}

function Workspace() {
  return (
    <div className="help-stack">
      <section className="help-card" aria-labelledby="ws-layout">
        <h2 id="ws-layout">The workspace</h2>
        <dl className="facts">
          <div>
            <dt>Projects</dt>
            <dd>
              Everything you enter belongs to a project, which is saved in this browser. The home page lists them and offers
              worked examples; opening an example makes a copy, so the example itself never changes. A project can be renamed,
              duplicated, exported and imported from the menu next to its name.
            </dd>
          </div>
          <div>
            <dt>Top bar</dt>
            <dd>
              One tab per load case (Tension, Compression, Bending, Combined), each with a status square: green when it is
              calculated, amber when Annex B does not apply or the section is too slender, grey when it is empty or waiting.
              The Explain switch, Overview and Help are on the right. The button at the far left hides the inputs column.
            </dd>
          </div>
          <div>
            <dt>Inputs column</dt>
            <dd>
              Five steps: material, section, the inputs of the load case, factors, and the optional member slenderness for the
              scope check. Nothing is pre-filled. Values the standard leaves open, such as <Sym text="γ_M0" /> and{" "}
              <Sym text="k_σ" />, start empty and are yours to give. <Sym text="E" />, <Sym text="ν" /> and <Sym text="Ω" /> are
              given in 5.1.5 and 7.4.3.5 of the standard.
            </dd>
          </div>
          <div>
            <dt>Result header</dt>
            <dd>
              The design resistance with its unit, symbol and clause, the gain over traditional design, and a comparison bar:
              grey is what traditional design gives, red is what the CSM adds. A status block replaces it when there is no
              result, and says why.
            </dd>
          </div>
          <div>
            <dt>Canvas views</dt>
            <dd>
              Strain · stress shows the section, the strain, the stress and the forces, and the hatched part marks the strength
              above <Sym text="f_y" /> that strain hardening adds. 3D shows the member. Material shows the stress-strain curve.
              Slenderness shows how far the section may strain. Interaction shows the combined load against the capacity curve.
              Each load case offers the views that apply to it.
            </dd>
          </div>
          <div>
            <dt>Load slider</dt>
            <dd>
              Under the canvas. It loads the section from nothing to the strain limit, and every view follows it. The marks show
              first yield and the limit.
            </dd>
          </div>
          <div>
            <dt>Drawer</dt>
            <dd>
              At the bottom, closed until you open a tab. Decision path shows how the rule was chosen, step by step. Key values
              lists the main numbers with their clauses. Full working lists every formula with the numbers put in and its source.
              Clicking a key value jumps to its line in the working.
            </dd>
          </div>
          <div>
            <dt>Explain switch</dt>
            <dd>
              On, the tabs read Pull, Squeeze, Bending and Squeeze + bending, and short reasons and hints appear. Off, the
              engineering terms are used. It is off until you switch it on.
            </dd>
          </div>
          <div>
            <dt>Resizing</dt>
            <dd>
              Drag the edge of the inputs column or the top edge of the drawer. A double click on an edge resets it. The sizes are
              remembered.
            </dd>
          </div>
          <div>
            <dt>Overview</dt>
            <dd>
              One document with the inputs, the resistances of all four load cases, the scope checks, the notes and the full
              working. The Print button prints it on A4, or saves it as a PDF from the print dialog.
            </dd>
          </div>
        </dl>
        <p className="muted">
          Every number comes from the calculation engine with its clause. The website only formats it and draws it.
        </p>
      </section>
    </div>
  );
}

function NotBuilt() {
  return (
    <div className="help-stack">
      <section className="help-card" aria-labelledby="nb-title">
        <h2 id="nb-title">What is not built</h2>
        <p>These parts of Annex B or of its method are not in this website. Where one affects a result, the result says so.</p>
        <ul className="plain">
          <li>
            <strong>Finite strip <Sym text="σ_cr,cs" />.</strong> <Sym text="σ_cr,cs" /> comes from the plate formula B.9, or from a
            value you type. The finite strip value is not available in this website, and neither is the split of the buckling
            mode into global, distortional, local and other modes (G/D/L/O).
          </li>
          <li>
            <strong>Neutral axis at an angle.</strong> For a section that is not symmetric about the bending axis (B.6.3.3), the
            equilibrium axis is not solved at an angle. The mid-distance approximation of B.6.3.3(3) is used and the result says
            so.
          </li>
          <li>
            <strong>Member buckling (8.3).</strong> Every resistance is a cross-section resistance. Flexural, torsional and
            lateral-torsional buckling of the member are outside Annex B and are not checked.
          </li>
          <li>
            <strong>Shear.</strong> Shear resistance is not calculated.
          </li>
          <li>
            <strong>Holes in tension (B.6.1(2)).</strong> The method covers sections without holes; with holes the engine stops
            and points to the other standards.
          </li>
        </ul>
        <p className="muted">
          Annex B gives resistances, not a comparison with a force except in the combined case. Load combinations and partial
          factors beyond those you enter are outside it.
        </p>
      </section>
    </div>
  );
}

export function HelpPage() {
  const [topic, setTopic] = useState<Topic>("overview");
  return (
    <div className="help-page">
      <TopBar project={null} active="help" />
      <main className="page">
        <DiagramDefs />
        <h1>Help</h1>
        <div className="help-tabs" role="tablist" aria-label="Topic">
          {TOPICS.map((t) => (
            <button key={t.id} type="button" role="tab" className="tab" aria-selected={topic === t.id} onClick={() => setTopic(t.id)}>
              {t.label}
            </button>
          ))}
        </div>
        <div className="help-body" role="tabpanel">
          {topic === "overview" ? <Overview /> : null}
          {topic === "workspace" ? <Workspace /> : null}
          {topic === "buckling" ? <BucklingBending /> : null}
          {topic === "is800" ? <WhyNotIs800 /> : null}
          {topic === "modules" ? <Modules /> : null}
          {topic === "signs" ? <SignConvention /> : null}
          {topic === "symbols" ? <SymbolsBrowser /> : null}
          {topic === "notbuilt" ? <NotBuilt /> : null}
        </div>
      </main>
    </div>
  );
}
