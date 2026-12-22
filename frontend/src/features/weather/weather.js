import { WEEKDAYS_SHORT, addDays, fromIso, shortDate, toIso } from "../../lib/dates.js";

export const round = (t) => `${Math.round(t)}°`;
export const hourOf = (iso) => iso.slice(11, 16);

/** „Dziś”, „Jutro” albo „Pn 22.12”. */
export function dayLabel(iso, today = new Date()) {
  if (iso === toIso(today)) return "Dziś";
  if (iso === toIso(addDays(today, 1))) return "Jutro";
  const d = fromIso(iso);
  return `${WEEKDAYS_SHORT[(d.getDay() + 6) % 7]} ${shortDate(d)}`;
}

/** Jedno zdanie o opadach w prognozie godzinowej. */
export function rainSummary(hourly, today = new Date()) {
  const wet = hourly.find((x) => x.precipitation >= 0.1 || (x.precipitation_probability ?? 0) >= 50);
  if (!wet) return "Bez opadów w ciągu najbliższych 48 godzin.";
  const when = `${dayLabel(wet.time.slice(0, 10), today).toLowerCase()} ok. ${hourOf(wet.time)}`;
  const total = hourly.reduce((s, x) => s + x.precipitation, 0);
  return `Opady możliwe od: ${when} (${wet.precipitation_probability ?? 0}%). Suma w 48 h: ${total.toFixed(1)} mm.`;
}
