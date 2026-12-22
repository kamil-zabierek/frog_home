import { addDays, fromIso, monthGridDays, startOfWeek, toIso } from "../../lib/dates.js";

export const VIEWS = [
  { key: "year", label: "Rok" },
  { key: "month", label: "Miesiąc" },
  { key: "week", label: "Tydzień" },
];

/** Pierwszy i ostatni dzień widoku. */
export function visibleRange(view, cursor) {
  if (view === "year") {
    return [new Date(cursor.getFullYear(), 0, 1), new Date(cursor.getFullYear(), 11, 31)];
  }
  if (view === "month") {
    const days = monthGridDays(cursor.getFullYear(), cursor.getMonth());
    return [days[0], days[days.length - 1]];
  }
  const monday = startOfWeek(cursor);
  return [monday, addDays(monday, 6)];
}

/** Kursor przesunięty o `step` lat / miesięcy / tygodni. */
export function shiftCursor(view, cursor, step) {
  if (view === "year") return new Date(cursor.getFullYear() + step, cursor.getMonth(), 1);
  if (view === "month") return new Date(cursor.getFullYear(), cursor.getMonth() + step, 1);
  return addDays(cursor, 7 * step);
}

/** Opis godzin wydarzenia w danym dniu (wydarzenia kilkudniowe: „od …” / „do …”). */
export function timeLabel(ev, dayIso) {
  const first = dayIso === ev.start_date;
  const last = dayIso === ev.end_date;
  if (!ev.start_time) return "";
  if (first && last) return ev.end_time ? `${ev.start_time}–${ev.end_time}` : ev.start_time;
  if (first) return `od ${ev.start_time}`;
  if (last && ev.end_time) return `do ${ev.end_time}`;
  return "";
}

/** Klucz sortowania w obrębie dnia: najpierw całodniowe, potem wg godziny. */
function sortKey(ev, dayIso) {
  if (!timeLabel(ev, dayIso)) return "0";
  return `1${dayIso === ev.start_date ? ev.start_time : "00:00"}`;
}

/**
 * Wydarzenia rozpisane na dni zakresu: { "RRRR-MM-DD": [wydarzenia] }.
 * Kilkudniowe trafiają do każdego dnia; osoby z `hidden` są pomijane (czynność bez osoby — nigdy).
 */
export function eventsByDay(events, [rangeStart, rangeEnd], hidden = []) {
  const byDay = {};
  for (const ev of events) {
    if (ev.person && hidden.includes(ev.person)) continue;
    const from = fromIso(ev.start_date) < rangeStart ? rangeStart : fromIso(ev.start_date);
    const to = fromIso(ev.end_date) > rangeEnd ? rangeEnd : fromIso(ev.end_date);
    for (let d = from; d <= to; d = addDays(d, 1)) {
      (byDay[toIso(d)] ??= []).push(ev);
    }
  }
  for (const [iso, list] of Object.entries(byDay)) {
    list.sort((a, b) => sortKey(a, iso).localeCompare(sortKey(b, iso)));
  }
  return byDay;
}

export const eventKey = (ev) => `${ev.kind}-${ev.id}`;
export const eventTitle = (ev) => (ev.kind === "chore" ? `🧹 ${ev.title}` : ev.title);
