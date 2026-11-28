import { afterEach, describe, expect, it, vi } from "vitest";
import { postJson } from "./portfolio";

afterEach(() => vi.unstubAllGlobals());

describe("postJson API failures", () => {
  it("surfaces a structured backend error without losing its message", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ error: "The uploaded file is invalid." }), {
        status: 422,
        headers: { "Content-Type": "application/json" },
      }),
    ));

    await expect(postJson("/api/analyze", { csv: "bad" })).rejects.toThrow(
      "The uploaded file is invalid.",
    );
  });

  it("uses a safe fallback for non-JSON server errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response("<html>gateway error</html>", { status: 502 }),
    ));

    await expect(postJson("/api/monitor", { rows: [] })).rejects.toThrow(
      "The request could not be completed.",
    );
  });
});
