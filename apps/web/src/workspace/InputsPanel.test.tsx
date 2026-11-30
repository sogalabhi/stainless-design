import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import { installMockApi } from "../test/mockApi";
import { placeError } from "./errors";
import { buildRequest, missingBySection } from "./requests";
import { emptyInputs } from "./model";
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

async function openNew(user: ReturnType<typeof userEvent.setup>) {
  mount();
  await user.click(screen.getByRole("button", { name: "New project" }));
}
const field = (key: string) => document.querySelector<HTMLElement>(`[data-field="${key}"]`)!;

beforeEach(() => {
  installMockApi();
  localStorage.clear();
  window.location.hash = "#/";
});
afterEach(cleanup);

describe("material", () => {
  it("fills f_y and f_u from Table 5.1 when a grade is chosen, with the source shown, and E stays empty", async () => {
    const user = userEvent.setup();
    await openNew(user);
    await waitFor(() => expect(within(field("grade")).getAllByRole("option").length).toBeGreaterThan(2));
    await user.selectOptions(within(field("grade")).getByRole("combobox"), "1.4301");
    expect(within(field("fy")).getByRole("status")).toHaveTextContent("210");
    expect(field("fy")).toHaveTextContent("Table 5.1, 1.4301");
    expect(within(field("E")).getByRole("spinbutton")).toHaveValue(null);
  });

  it("asks for the 5.1.2.3 inputs of a press braked section, with r = 2t as an explicit checkbox", async () => {
    const user = userEvent.setup();
    await openNew(user);
    await user.selectOptions(within(field("enhanced")).getByRole("combobox"), "cold");
    await user.selectOptions(within(field("coldProduct")).getByRole("combobox"), "press_braked");
    for (const key of ["coldThickness", "elongation", "coldArea", "bendRadius", "corners"]) expect(field(key)).toBeTruthy();
    await user.click(within(field("bendRadius2t")).getByRole("checkbox"));
    expect(document.querySelector('[data-field="bendRadius"]')).toBeNull();
  });
});

describe("section", () => {
  it("offers the six shapes, then fabrication and the dimensions of the shape", async () => {
    const user = userEvent.setup();
    await openNew(user);
    const shape = within(field("sectionType")).getByRole("combobox");
    expect(within(shape).getAllByRole("option")).toHaveLength(7); // placeholder and six shapes
    await user.selectOptions(shape, "I-section");
    await user.selectOptions(within(field("fabrication")).getByRole("combobox"), "rolled");
    for (const key of ["h", "b", "tw", "tf", "r"]) expect(field(key)).toBeTruthy();
    await user.type(within(field("h")).getByRole("spinbutton"), "200");
    expect(within(field("h")).getByRole("spinbutton")).toHaveValue(200);
  });
});

describe("bending contextual fields", () => {
  async function bendingWith(user: ReturnType<typeof userEvent.setup>, lambda: string) {
    await openNew(user);
    await user.click(screen.getByRole("tab", { name: /^Bending$/ }));
    await user.selectOptions(within(field("sectionType")).getByRole("combobox"), "I-section");
    await user.type(within(field("lambdaLT")).getByRole("spinbutton"), lambda);
  }
  it("shows M_c,Rd only for 0.2 < λ_LT <= 0.4, and says it is computed when left empty", async () => {
    const user = userEvent.setup();
    await bendingWith(user, "0.1");
    expect(document.querySelector('[data-field="mCRd"]')).toBeNull();
    await user.clear(within(field("lambdaLT")).getByRole("spinbutton"));
    await user.type(within(field("lambdaLT")).getByRole("spinbutton"), "0.3");
    expect(field("mCRd")).toBeTruthy();
    expect(screen.getByText(/Left empty, the engine computes/)).toBeInTheDocument();
    await user.clear(within(field("lambdaLT")).getByRole("spinbutton"));
    await user.type(within(field("lambdaLT")).getByRole("spinbutton"), "0.5");
    expect(document.querySelector('[data-field="mCRd"]')).toBeNull();
  });
});

describe("requests and errors", () => {
  it("builds no request from an empty project and lists what is missing", () => {
    const inputs = emptyInputs();
    expect(buildRequest(inputs, "tension")).toBeNull();
    expect(missingBySection(inputs, "tension").factors.map((i) => i.field)).toContain("gammaM0");
  });
  it("places a 422 on the field it names and sends the rest to the step", () => {
    const named = new ApiError("x", "ValidationError", [{ path: ["tension", "gamma_m0"], message: "Field required" }]);
    expect(placeError(named, "tension")).toEqual({ fields: { gammaM0: "Required" }, general: null });
    const asked = new ApiError("section template (8.2.2(5)): please give r.", "InvalidSectionError");
    expect(placeError(asked, "bending").fields.r).toContain("please give r");
    const other = new ApiError("Something else.", "InvalidSectionError");
    expect(placeError(other, "bending")).toEqual({ fields: {}, general: "Something else." });
  });
  it("shows a 422 from the engine beside the field it names", async () => {
    const real = globalThis.fetch;
    globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      if (String(input).endsWith("/tension")) {
        return new Response(JSON.stringify({ detail: [{ type: "greater_than", loc: ["body", "tension", "area"], msg: "Input should be greater than 0" }] }), { status: 422, headers: { "Content-Type": "application/json" } });
      }
      return real(input, init);
    }) as typeof fetch;
    const user = userEvent.setup();
    await openNew(user);
    await user.selectOptions(within(field("grade")).getByRole("combobox"), "1.4301").catch(() => undefined);
    await user.type(within(field("E")).getByRole("spinbutton"), "200000");
    await user.type(within(field("area")).getByRole("spinbutton"), "-5");
    await user.type(within(field("gammaM0")).getByRole("spinbutton"), "1.1");
    await waitFor(() => expect(within(field("area")).getByRole("alert")).toHaveTextContent("greater than 0"), { timeout: 3000 });
  });
});
