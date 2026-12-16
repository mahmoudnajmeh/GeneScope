import { describe, expect, it } from "vitest";
import { metric } from "./Research";

describe("research metrics", () => {
  it("formats model metric proportions as percentages", () => {
    expect(metric(0.710389)).toBe("71.0%");
    expect(metric(0.5)).toBe("50.0%");
    expect(metric(0)).toBe("0.0%");
  });
});
