import { Home } from "./Home";
import { Shell } from "./Shell";
import { TopBar } from "./TopBar";
import { navigate } from "./route";
import { useStore } from "./store";
import "./tokens.css";
import "./legacy.css";
import "./workspace.css";

function Missing() {
  return (
    <div>
      <TopBar project={null} />
      <main className="page">
        <h1>Project not found</h1>
        <p><button type="button" className="link" onClick={() => navigate({ page: "home" })}>Back to projects</button></p>
      </main>
    </div>
  );
}

function Plain({ title, children, projectId }: { title: string; children: string; projectId: string | null }) {
  const { projects } = useStore();
  const project = projects.find((p) => p.id === projectId) ?? null;
  return (
    <div>
      <TopBar project={project} active={projectId ? "overview" : "help"} />
      <main className="page">
        <h1>{title}</h1>
        <p className="empty-line">{children}</p>
      </main>
    </div>
  );
}

export function WorkspaceApp() {
  const { route, projects } = useStore();
  if (route.page === "home") return <Home />;
  if (route.page === "help") return <Plain title="Help" projectId={null}>The help pages are not written yet.</Plain>;
  const project = projects.find((p) => p.id === route.projectId);
  if (!project) return <Missing />;
  if (route.page === "overview") return <Plain title="Overview" projectId={project.id}>The overview of resistances and scope checks is not built yet.</Plain>;
  return <Shell project={project} loadCase={route.loadCase} />;
}
