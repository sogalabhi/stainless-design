import { EXAMPLES } from "../projects/examples";
import { caseState } from "./status";
import { LOAD_CASES, type Project } from "./model";
import { loadCaseName } from "../explain/content";
import { ImportButton, TopBar } from "./TopBar";
import { useStore } from "./store";
import { WhyStory } from "./WhyStory";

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
  return (
    <div>
      <TopBar project={null} />
      <main className="page">
        <div className="page-top">
          <h1>Projects</h1>
          <div className="row">
            <ImportButton>Import project</ImportButton>
            <button type="button" className="btn primary" onClick={() => store.createProject()}>New project</button>
          </div>
        </div>
        <div className="home">
          <div className="home-lists">
        {store.projects.length === 0 ? (
          <p className="empty-line">No projects yet. Start a new one, or open an example below.</p>
        ) : (
          <div className="cards">
            {store.projects.map((p) => (
              <article key={p.id} className="card">
                <h3>{p.name}</h3>
                <div className="meta">{sectionInWords(p)}</div>
                <div className="meta">
                  {LOAD_CASES.filter((c) => caseState(p.inputs, c) === "ready").map((c) => loadCaseName(c, store.explain)).join(", ") || "No load case ready"}
                </div>
                <div className="meta">Edited {when(p.updatedAt)}</div>
                <div className="actions">
                  <button type="button" className="link" onClick={() => store.openProject(p.id)}>Open</button>
                  <button type="button" className="link" onClick={() => store.duplicateProject(p.id)}>Duplicate</button>
                  <button type="button" className="link" onClick={() => store.deleteProject(p.id)}>Delete</button>
                </div>
              </article>
            ))}
          </div>
        )}
        <h2>Examples</h2>
        <div className="cards">
          {EXAMPLES.map((e) => (
            <article key={e.id} className="card">
              <h3>{e.name}</h3>
              <div className="meta">{e.shows}</div>
              <details className="sources">
                <summary>Where the values come from</summary>
                <ul>
                  {e.fields.map((f) => (
                    <li key={f.label}>{f.label}: {f.source}</li>
                  ))}
                </ul>
              </details>
              <div className="actions">
                <button type="button" className="link" onClick={() => store.openExample(e.id)}>Open a copy</button>
              </div>
            </article>
          ))}
        </div>
          </div>
          <WhyStory />
        </div>
      </main>
    </div>
  );
}
