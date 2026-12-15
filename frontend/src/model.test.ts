import { describe, expect, it } from "vitest";
import { query } from "./model";
describe("query", () => {
  it("preserves search characters", () => {
    const p = new URLSearchParams(query("BRCA1", "Uncertain", "A&B"));
    expect(p.get("search")).toBe("A&B");
    expect(p.get("gene")).toBe("BRCA1");
  });
});
