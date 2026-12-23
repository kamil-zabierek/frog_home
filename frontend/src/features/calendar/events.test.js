import { describe, expect, it } from "vitest";
import { eventKey, eventsByDay, filterEventList, seriesOf, shiftCursor, timeLabel, visibleRange } from "./events.js";

const ev = (over) => ({
  kind: "event",
  id: 1,
  person: "kamil",
  start_date: "2026-12-23",
  end_date: "2026-12-23",
  start_time: null,
  end_time: null,
  ...over,
});

describe("timeLabel", () => {
  it("describes one-day and multi-day events", () => {
    expect(timeLabel(ev({ start_time: "10:00", end_time: "11:30" }), "2026-12-23")).toBe("10:00–11:30");
    const trip = ev({ end_date: "2026-12-25", start_time: "08:00", end_time: "18:00" });
    expect(timeLabel(trip, "2026-12-23")).toBe("od 08:00");
    expect(timeLabel(trip, "2026-12-24")).toBe("");
    expect(timeLabel(trip, "2026-12-25")).toBe("do 18:00");
    expect(timeLabel(ev(), "2026-12-23")).toBe("");
  });
});

describe("eventsByDay", () => {
  const range = [new Date(2026, 11, 21), new Date(2026, 11, 27)];

  it("spreads multi-day events, clips to the range and sorts all-day first", () => {
    const events = [
      ev({ id: 1, start_time: "09:00" }),
      ev({ id: 2 }),
      ev({ id: 3, start_date: "2026-12-20", end_date: "2026-12-22" }),
    ];
    const byDay = eventsByDay(events, range);
    expect(byDay["2026-12-23"].map((e) => e.id)).toEqual([2, 1]);
    expect(Object.keys(byDay).sort()).toEqual(["2026-12-21", "2026-12-22", "2026-12-23"]);
  });

  it("hides people but never chores without a person", () => {
    const events = [ev({ id: 1 }), ev({ id: 2, kind: "chore", person: null })];
    expect(eventsByDay(events, range, ["kamil"])["2026-12-23"].map((e) => e.id)).toEqual([2]);
  });
});

describe("navigation", () => {
  it("covers whole weeks of the month and shifts by the view unit", () => {
    const [start, end] = visibleRange("month", new Date(2026, 11, 15));
    expect([start.getDay(), end.getDay()]).toEqual([1, 0]); // poniedziałek – niedziela
    expect(shiftCursor("month", new Date(2026, 11, 31), 1)).toEqual(new Date(2027, 0, 1));
    expect(shiftCursor("week", new Date(2026, 11, 22), -1)).toEqual(new Date(2026, 11, 15));
    expect(shiftCursor("year", new Date(2026, 5, 10), 1)).toEqual(new Date(2027, 5, 1));
  });
});

describe("event list", () => {
  const list = [
    ev({ id: 1, person: "kamil", past: true }),
    ev({ id: 2, person: "auto", recurrence: "yearly", past: false }),
    ev({ id: 3, person: "kamil", past: false }),
  ];
  const ids = (opts) => filterEventList(list, opts).map((e) => e.id);

  it("filters by hidden categories, recurrence and past events", () => {
    expect(ids()).toEqual([2, 3]);
    expect(ids({ showPast: true })).toEqual([1, 2, 3]);
    expect(ids({ hidden: ["auto"] })).toEqual([3]);
    expect(ids({ repeat: "recurring" })).toEqual([2]);
    expect(ids({ repeat: "single", showPast: true })).toEqual([1, 3]);
  });

  it("edits a recurring event as a whole series", () => {
    const occurrence = ev({
      start_date: "2027-02-12",
      end_date: "2027-02-12",
      series_start: "2027-01-29",
      series_end: "2027-01-29",
    });
    expect(seriesOf(occurrence)).toMatchObject({ start_date: "2027-01-29", end_date: "2027-01-29" });
    expect(eventKey(occurrence)).toBe("event-1-2027-02-12");
  });
});
