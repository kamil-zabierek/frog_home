import { describe, expect, it } from "vitest";
import { LiveVersions } from "./liveVersions.js";

describe("LiveVersions", () => {
  it("refreshes for foreign changes and skips own ones", () => {
    const v = new LiveVersions();
    v.reset(10);
    v.markOwn(11);
    expect(v.consume(11)).toBe(false); // tylko moja zmiana
    expect(v.consume(12)).toBe(true); // cudza
  });

  it("detects a foreign change hidden in a coalesced event", () => {
    const v = new LiveVersions();
    v.reset(5);
    v.markOwn(7);
    // Zdarzenia 6 (cudze) i 7 (moje) przyszły jako jedno: „7”.
    expect(v.consume(7)).toBe(true);
  });

  it("always refreshes before the first hello and after a server restart", () => {
    const v = new LiveVersions();
    expect(v.consume(3)).toBe(true);
    v.reset(50);
    v.markOwn(51);
    v.reset(0); // restart serwera: stare numery „własne” nie mogą ukryć nowych cudzych
    expect(v.consume(1)).toBe(true);
  });

  it("ignores stale versions without skipping", () => {
    const v = new LiveVersions();
    v.reset(10);
    expect(v.consume(9)).toBe(true);
  });
});
