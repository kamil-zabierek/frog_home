import { describe, expect, it } from "vitest";
import { dayLabel, rainSummary } from "./weather.js";

const today = new Date(2026, 11, 22);

describe("weather", () => {
  it("labels days relative to today", () => {
    expect(dayLabel("2026-12-22", today)).toBe("Dziś");
    expect(dayLabel("2026-12-23", today)).toBe("Jutro");
    expect(dayLabel("2026-12-24", today)).toBe("Cz 24.12");
  });

  it("summarises rain", () => {
    const dry = [{ time: "2026-12-22T10:00", precipitation: 0, precipitation_probability: 10 }];
    expect(rainSummary(dry, today)).toBe("Bez opadów w ciągu najbliższych 48 godzin.");
    const wet = [...dry, { time: "2026-12-23T15:00", precipitation: 1.2, precipitation_probability: 70 }];
    expect(rainSummary(wet, today)).toBe("Opady możliwe od: jutro ok. 15:00 (70%). Suma w 48 h: 1.2 mm.");
  });
});
