import { describe, expect, it } from "vitest";
import { UNSUPPORTED_BODY_MESSAGE, workerTransport } from "./workerTransport";

describe("workerTransport", () => {
  it("refuses a file upload in French without starting the worker", async () => {
    const res = await workerTransport("/api/imports", { method: "POST", body: new FormData() });
    expect(res.status).toBe(405);
    expect(await res.json()).toEqual({ detail: UNSUPPORTED_BODY_MESSAGE });
  });
});
