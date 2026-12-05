import { describe, expect, it } from "vitest";
import { NAV, TABLET_GREYED } from "./nav";

describe("TABLET_GREYED", () => {
  it("only lists pages of the navigation", () => {
    const hrefs = NAV.map((p) => p.href);
    for (const href of TABLET_GREYED) expect(hrefs, href).toContain(href);
  });
});
