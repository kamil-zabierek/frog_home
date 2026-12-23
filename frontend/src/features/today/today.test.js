import { describe, expect, it } from "vitest";
import { choresForDay, fullDate, sunTimes } from "./today.js";

describe("fullDate", () => {
  it("formats weekday and date in Polish", () => {
    expect(fullDate(new Date(2026, 11, 23))).toBe("Środa, 23 grudnia 2026");
  });
});

describe("sunTimes", () => {
  const daily = [{ date: "2026-12-23", sunrise: "2026-12-23T07:43", sunset: "2026-12-23T15:28" }];

  it("takes times for the given day and computes day length", () => {
    expect(sunTimes(daily, "2026-12-23")).toEqual({ sunrise: "07:43", sunset: "15:28", length: "7 h 45 min" });
  });

  it("returns null without data", () => {
    expect(sunTimes(daily, "2026-12-24")).toBeNull();
    expect(sunTimes(undefined, "2026-12-23")).toBeNull();
  });
});

describe("choresForDay", () => {
  it("keeps undone chores due today or earlier, oldest first", () => {
    const chores = [
      { id: 1, done: false, due_date: "2026-12-23" },
      { id: 2, done: false, due_date: "2026-12-20" },
      { id: 3, done: true, due_date: "2026-12-23" },
      { id: 4, done: false, due_date: "2026-12-24" },
      { id: 5, done: false, due_date: null },
    ];
    expect(choresForDay(chores, "2026-12-23").map((c) => c.id)).toEqual([2, 1]);
  });
});
