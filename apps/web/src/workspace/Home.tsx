import { useMemo, useState } from "react";
import { SectionShape } from "../components/SectionShape";
import { loadCaseName } from "../explain/content";
import { EXAMPLES, exampleInputs } from "../projects/examples";
import { BeamHero } from "./BeamHero";
import { LOAD_CASES, type Project } from "./model";
import { useReference } from "./reference";
import { caseState } from "./status";
import { useStore } from "./store";
import { ImportButton, TopBar } from "./TopBar";
import { WhyStory } from "./WhyStory";

/** px per mm of the example sections: one scale for all, so their sizes compare */
const SHELF_SCALE = 0.62;

function sectionInWords(project: Project): string {
  const { deformation, material } = project.inputs;
  const shape = deformation.shape ?? "no section yet";
  const grade = material.designation !== "custom" ? `, ${material.designation}` : "";
  return `${shape}${grade}`;
}

function when(t: number): string {
  return new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export function Home() {
  const store = useStore();
  const reference = useReference();
  const [beamShare, setBeamShare] = useState(0);
  const examples = useMemo(() => EXAMPLES.map((e) => ({ ...e, section: exampleInputs(e).deformation })), []);
  return (
    <div className="home-page">
      <TopBar project={null} />
      <main>
        <BeamHero reference={reference} share={beamShare} setShare={setBeamShare} />

        <div className="band">
          <section aria-labelledby="projects">
            <div className="band-head">
              <h2 id="projects">Projects</h2>
              <ImportButton>Import project</ImportButton>
            </div>
            {store.projects.length === 0 ? (
              <p className="empty-line">No projects yet. Start a new one, or open an example below. Projects are kept in this browser.</p>
            ) : (
              <div className="project-list">
                {store.projects.map((p) => (
                  <article key={p.id} className="project-row">
                    <span className="project-shape"><SectionShape section={p.inputs.deformation} fit={40} /></span>
                    <div>
                      <h3>{p.name}</h3>
                      <div className="meta">{sectionInWords(p)}</div>
                    </div>
                    <div className="meta">
                      {LOAD_CASES.filter((c) => caseState(p.inputs, c) === "ready").map((c) => loadCaseName(c, store.explain)).join(", ") || "No load case ready"}
                    </div>
                    <div className="meta">Edited {when(p.updatedAt)}</div>
                    <div className="actions">
                      <button type="button" className="link stretch" onClick={() => store.openProject(p.id)}>Open</button>
                      <button type="button" className="link" onClick={() => store.duplicateProject(p.id)}>Duplicate</button>
                      <button type="button" className="link" onClick={() => store.deleteProject(p.id)}>Delete</button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <section aria-labelledby="examples">
            <div className="band-head">
              <h2 id="examples">Examples</h2>
              <span className="scale-bar"><span style={{ width: 100 * SHELF_SCALE }} aria-hidden="true" />100 mm, all sections to one scale</span>
            </div>
            <div className="shelf">
              {examples.map((e) => (
                <article key={e.id} className="shelf-item">
                  <div className="shelf-shape"><SectionShape section={e.section} scale={SHELF_SCALE} /></div>
                  <h3>{e.name}</h3>
                  <p className="meta">{e.shows}</p>
                  <button type="button" className="link stretch" onClick={() => store.openExample(e.id)}>Open a copy</button>
                  <details className="sources">
                    <summary>Where the values come from</summary>
                    <ul>
                      {e.fields.map((f) => (
                        <li key={f.label}>{f.label}: {f.source}</li>
                      ))}
                    </ul>
                  </details>
                </article>
              ))}
            </div>
          </section>
        </div>

        <WhyStory reference={reference} beamShare={beamShare} />
      </main>
    </div>
  );
}
