import { useEffect, useState } from "react";
import { defaultView, isLoadCase, isView, type LoadCase, type View } from "./model";

export type Route =
  | { page: "home" }
  | { page: "workspace"; projectId: string; loadCase: LoadCase; view: View }
  | { page: "overview"; projectId: string }
  | { page: "help" };

/** `#/` home; `#/p/<id>/<loadCase>/<view>` a project; `#/p/<id>/overview`; `#/help`. */
export function parseHash(hash: string): Route {
  const parts = hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  if (parts[0] === "help") return { page: "help" };
  if (parts[0] === "p" && parts[1]) {
    if (parts[2] === "overview") return { page: "overview", projectId: parts[1] };
    const loadCase = isLoadCase(parts[2]) ? parts[2] : "tension";
    const view = isView(parts[3]) ? parts[3] : defaultView(loadCase);
    return { page: "workspace", projectId: parts[1], loadCase, view };
  }
  return { page: "home" };
}

export function hashFor(route: Route): string {
  switch (route.page) {
    case "home":
      return "#/";
    case "help":
      return "#/help";
    case "overview":
      return `#/p/${route.projectId}/overview`;
    case "workspace":
      return `#/p/${route.projectId}/${route.loadCase}/${route.view}`;
  }
}

export function navigate(route: Route): void {
  window.location.hash = hashFor(route);
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseHash(window.location.hash));
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash));
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return route;
}
