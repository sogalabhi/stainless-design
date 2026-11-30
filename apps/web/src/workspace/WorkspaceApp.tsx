import { Home } from "./Home";
import { HelpPage } from "../help/HelpPage";
import { Overview } from "./Overview";
import { Shell } from "./Shell";
import { TopBar } from "./TopBar";
import { navigate } from "./route";
import { useStore } from "./store";
import "./tokens.css";
import "./legacy.css";
import "./workspace.css";
import "./overview.css";
import "../help/help.css";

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

export function WorkspaceApp() {
  const { route, projects } = useStore();
  if (route.page === "home") return <Home />;
  if (route.page === "help") return <HelpPage />;
  const project = projects.find((p) => p.id === route.projectId);
  if (!project) return <Missing />;
  if (route.page === "overview") return <Overview project={project} />;
  return <Shell project={project} loadCase={route.loadCase} />;
}
