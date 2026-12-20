import { describe, expect, it } from "vitest";
import { formatPercent } from "@/utils/format";

describe("formatPercent", () => {
  it("groups large percentages for readability", () => {
    expect(formatPercent("13201100", 2)).toBe("13,201,100.00%");
  });
});
