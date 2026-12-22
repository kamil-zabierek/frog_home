import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, errorMessage } from "./client.js";
import { liveVersions } from "./liveVersions.js";

describe("errorMessage", () => {
  it("passes plain FastAPI details", () => {
    expect(errorMessage("Nie znaleziono", "x")).toBe("Nie znaleziono");
  });

  it("joins validation messages without the pydantic prefix", () => {
    const detail = [{ msg: "Value error, Nieznana osoba: x" }, { msg: "Field required" }];
    expect(errorMessage(detail, "x")).toBe("Nieznana osoba: x; Field required");
  });

  it("falls back for anything else", () => {
    expect(errorMessage(undefined, "Błąd 500")).toBe("Błąd 500");
  });
});

describe("api", () => {
  afterEach(() => vi.unstubAllGlobals());

  const respond = (status, body, headers = {}) =>
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(body === null ? null : JSON.stringify(body), { status, headers })),
    );

  it("returns JSON and null for 204", async () => {
    respond(200, { ok: 1 });
    expect(await api.get("/x")).toEqual({ ok: 1 });
    respond(204, null);
    expect(await api.del("/x")).toBeNull();
  });

  it("throws ApiError with status and message", async () => {
    respond(409, { detail: "„Jabłka” już jest na liście" });
    await expect(api.post("/shopping", {})).rejects.toEqual(new ApiError(409, "„Jabłka” już jest na liście"));
  });

  it("remembers versions of own changes", async () => {
    const spy = vi.spyOn(liveVersions, "markOwn");
    respond(200, {}, { "X-Live-Version": "42" });
    await api.post("/chores/1/done");
    expect(spy).toHaveBeenCalledWith(42);
  });

  it("describes server errors without details in Polish", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("<html>", { status: 502, statusText: "Bad Gateway" })),
    );
    await expect(api.get("/x")).rejects.toMatchObject({ status: 502, message: "Serwer chwilowo nie odpowiada (502)" });
  });

  it("reports a network failure in Polish", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Promise.reject(new TypeError("Failed to fetch"))),
    );
    await expect(api.get("/x")).rejects.toMatchObject({ status: 0, message: "Brak połączenia z serwerem" });
  });
});
