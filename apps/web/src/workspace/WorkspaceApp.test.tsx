import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { installMockApi } from "../test/mockApi";
import { StoreProvider } from "./store";
import { WorkspaceApp } from "./WorkspaceApp";

function mount() {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <StoreProvider>
        <WorkspaceApp />
      </StoreProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  installMockApi();
  localStorage.clear();
  window.location.hash = "#/";
});
afterEach(cleanup);

describe("workspace", () => {
  it("starts with no projects and creates an empty one", async () => {
    const user = userEvent.setup();
    mount();
    expect(screen.getByText(/No projects yet/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "New project" }));
    expect(await screen.findByRole("heading", { name: "Nothing to calculate yet", hidden: true }).catch(() => null)).toBeNull();
    expect(screen.getByText("Nothing to calculate yet")).toBeInTheDocument();
    expect(screen.getAllByPlaceholderText("–").length).toBeGreaterThan(3); // empty fields show an en dash
  });

  it("opens an example as a copy, keeps it across a remount, and leaves the example alone", async () => {
    const user = userEvent.setup();
    const first = mount();
    await user.click(screen.getAllByRole("button", { name: "Open a copy" })[0]);
    expect(document.querySelector<HTMLInputElement>(`[data-field="E"] input`)).toHaveValue(200000);
    first.unmount();
    window.location.hash = "#/";
    mount();
    expect(screen.getAllByText("Rolled I 200×100×5.6×8.5, 1.4301").length).toBeGreaterThanOrEqual(2); // the card and the example
    await user.click(screen.getAllByRole("button", { name: "Open a copy" })[0]);
    expect(JSON.parse(localStorage.getItem("stainless-csm.projects.v1")!)).toHaveLength(2);
  });

  it("renders every load case, with Explain names off (the default) and on", async () => {
    const user = userEvent.setup();
    mount();
    await user.click(screen.getByRole("button", { name: "New project" }));
    const tabs = within(screen.getByRole("tablist", { name: "Load case" }));
    expect(tabs.getAllByRole("tab").map((t) => t.getAttribute("aria-label"))).toEqual(["Tension", "Compression", "Bending", "Combined"]);
    await user.click(screen.getByRole("switch", { name: "Explain" }));
    expect(localStorage.getItem("stainless-csm.explain.v1")).toBe("on");
    for (const name of ["Pull", "Squeeze", "Bending", "Squeeze + bending"]) {
      await user.click(tabs.getByRole("tab", { name }));
      expect(tabs.getByRole("tab", { name })).toHaveAttribute("aria-selected", "true");
      expect(screen.getByLabelText("Inputs")).toBeInTheDocument();
      expect(screen.getByText("Nothing to calculate yet")).toBeInTheDocument();
    }
    await user.click(screen.getByRole("switch", { name: "Explain" }));
    expect(tabs.getAllByRole("tab").map((t) => t.getAttribute("aria-label"))).toEqual(["Tension", "Compression", "Bending", "Combined"]);
    expect(localStorage.getItem("stainless-csm.explain.v1")).toBe("off");
  });

  it("opens and closes the drawer tabs", async () => {
    const user = userEvent.setup();
    mount();
    await user.click(screen.getByRole("button", { name: "New project" }));
    await user.click(screen.getByRole("tab", { name: "Key values" }));
    expect(screen.getByRole("tabpanel")).toBeInTheDocument();
    await user.click(screen.getByRole("tab", { name: "Key values" }));
    expect(screen.queryByRole("tabpanel")).toBeNull();
  });

  it("renames, duplicates and deletes from the project menu", async () => {
    const user = userEvent.setup();
    mount();
    await user.click(screen.getByRole("button", { name: "New project" }));
    await user.click(screen.getByRole("button", { name: "New project" }));
    const box = screen.getByLabelText("Project name");
    await user.clear(box);
    await user.type(box, "Beam A{Enter}");
    await user.click(screen.getByRole("menuitem", { name: "Duplicate" }));
    expect(screen.getByRole("button", { name: "Beam A (copy)" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Beam A (copy)" }));
    await user.click(screen.getByRole("menuitem", { name: "Delete" }));
    await user.click(screen.getByRole("menuitem", { name: "Delete for good" }));
    expect(screen.getByRole("heading", { name: "Projects" })).toBeInTheDocument();
    expect(screen.getByText("Beam A")).toBeInTheDocument();
    expect(screen.queryByText("Beam A (copy)")).toBeNull();
  });

  it("opens Help from the top bar and the Overview of a project, each with its tab marked", async () => {
    const user = userEvent.setup();
    mount();
    await user.click(screen.getByRole("button", { name: "New project" }));
    await user.click(screen.getByRole("button", { name: "Overview" }));
    expect(await screen.findByRole("heading", { name: "Resistances" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Overview" })).toHaveAttribute("aria-selected", "true");
    await user.click(screen.getByRole("button", { name: "Help" }));
    expect(screen.getByRole("heading", { name: "Help" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Help" })).toHaveAttribute("aria-selected", "true");
    expect(screen.queryByText(/not written yet|not built yet/)).toBeNull();
  });
});
