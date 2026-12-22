import { describe, expect, it } from "vitest";
import { choreChanges, formFromChore, visibleChores } from "./chores.js";

const chore = (over) => ({
  id: 1,
  name: "Łazienka",
  interval: "weekly",
  due_date: "2026-12-25",
  due_manual: false,
  done: false,
  person: null,
  in_calendar: false,
  reminder_days: null,
  ...over,
});

describe("visibleChores", () => {
  const today = new Date(2026, 11, 22);
  const list = [
    chore({ id: 1, due_date: "2026-12-28" }),
    chore({ id: 2, due_date: "2026-12-23" }),
    chore({ id: 3, due_date: "2027-02-01" }),
    chore({ id: 4, interval: "once", due_date: null }),
    chore({ id: 5, due_date: "2026-12-24", done: true }),
  ];

  it("shows the next week sorted by date, one-off chores without date last", () => {
    expect(visibleChores(list, "upcoming", today).map((c) => c.id)).toEqual([2, 1, 4]);
  });

  it("filters recurring and all", () => {
    expect(visibleChores(list, "recurring", today).map((c) => c.id)).toEqual([1, 2, 3, 5]);
    expect(visibleChores(list, "all", today)).toHaveLength(5);
  });
});

describe("choreChanges", () => {
  it("is empty when nothing changed", () => {
    const c = chore({ due_manual: true, person: "kamil" });
    expect(choreChanges(c, formFromChore(c))).toEqual({});
  });

  it("returns only changed fields, trimmed, with cleared values as null", () => {
    const c = chore({ due_manual: true, person: "kamil", reminder_days: 3 });
    const form = { ...formFromChore(c), name: " Łazienka ", due: "", person: null, reminder: 7 };
    expect(choreChanges(c, form)).toEqual({ due_date: null, person: null, reminder_days: 7 });
  });
});
