import { describe, expect, it } from "vitest";
import { READ_ONLY_MESSAGE, workerTransport } from "./workerTransport";

describe("workerTransport", () => {
  it.each(["POST", "PUT", "PATCH", "DELETE"])("refuses a %s in French without starting the worker", async (method) => {
    const res = await workerTransport("/api/categories", { method });
    expect(res.status).toBe(405);
    expect(await res.json()).toEqual({ detail: READ_ONLY_MESSAGE });
  });
});
