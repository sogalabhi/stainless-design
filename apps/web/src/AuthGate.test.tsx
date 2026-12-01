import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthGate } from "./AuthGate";

function stubStatus(status: object) {
  const assign = vi.fn();
  vi.stubGlobal("location", { pathname: "/p", search: "?q=1", assign });
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify(status))));
  return assign;
}

describe("AuthGate", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("redirects to /login and renders nothing when a login is needed", async () => {
    const assign = stubStatus({ enabled: true, authenticated: false });
    render(<AuthGate>dashboard</AuthGate>);
    await waitFor(() => expect(assign).toHaveBeenCalledWith("/login?next=" + encodeURIComponent("/p?q=1")));
    expect(screen.queryByText("dashboard")).toBeNull();
  });

  it("renders the app when logged in", async () => {
    stubStatus({ enabled: true, authenticated: true });
    render(<AuthGate>dashboard</AuthGate>);
    expect(await screen.findByText("dashboard")).toBeInTheDocument();
  });

  it("renders the app when auth is disabled", async () => {
    const assign = stubStatus({ enabled: false, authenticated: true });
    render(<AuthGate>dashboard</AuthGate>);
    expect(await screen.findByText("dashboard")).toBeInTheDocument();
    expect(assign).not.toHaveBeenCalled();
  });

  it("says the service is not available when the status call fails, and does not show the app", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("A server error has occurred", { status: 500 })));
    render(<AuthGate>dashboard</AuthGate>);
    expect(await screen.findByRole("alert")).toHaveTextContent("The calculation service is not available");
    expect(screen.queryByText("dashboard")).toBeNull();
  });

  it("says the same when the request cannot be made at all", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("network")));
    render(<AuthGate>dashboard</AuthGate>);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});
