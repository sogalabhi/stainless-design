import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "./client";

describe("login redirect", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("sends the browser to the login page on a 401 AuthRequired", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { pathname: "/some/page", search: "?a=1", assign });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Please log in", error_type: "AuthRequired" }), {
          status: 401,
        }),
      ),
    );
    await expect(api.grades()).rejects.toThrow("Please log in");
    expect(assign).toHaveBeenCalledWith("/login?next=" + encodeURIComponent("/some/page?a=1"));
  });

  it("does not redirect on other errors", async () => {
    const assign = vi.fn();
    vi.stubGlobal("location", { pathname: "/", search: "", assign });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "bad", error_type: "CSMError" }), { status: 422 }),
      ),
    );
    await expect(api.grades()).rejects.toThrow("bad");
    expect(assign).not.toHaveBeenCalled();
  });
});
