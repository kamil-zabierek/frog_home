// Daty kalendarza liczone lokalnie (bez stref czasowych): "RRRR-MM-DD" <-> Date o północy.

const pad = (n) => String(n).padStart(2, "0");

export const toIso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

export function fromIso(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}

export const addDays = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
export const addMonths = (d, n) => new Date(d.getFullYear(), d.getMonth() + n, 1);

/** Poniedziałek tygodnia, w którym leży `d`. */
export const startOfWeek = (d) => addDays(d, -((d.getDay() + 6) % 7));

/** Dni widoku miesiąca: pełne tygodnie (pon–nd) obejmujące cały miesiąc. */
export function monthGridDays(year, month) {
  const first = new Date(year, month, 1);
  const last = new Date(year, month + 1, 0);
  const days = [];
  for (let d = startOfWeek(first); d <= last || days.length % 7; d = addDays(d, 1)) {
    days.push(d);
  }
  return days;
}

export const WEEKDAYS_SHORT = ["Pn", "Wt", "Śr", "Cz", "Pt", "So", "Nd"];
export const WEEKDAYS = ["Poniedziałek", "Wtorek", "Środa", "Czwartek", "Piątek", "Sobota", "Niedziela"];

const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const fmtMonthYear = new Intl.DateTimeFormat("pl-PL", { month: "long", year: "numeric" });
const fmtMonth = new Intl.DateTimeFormat("pl-PL", { month: "long" });
const fmtDayMonth = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long" });
const fmtDayMonthYear = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric" });

export const monthTitle = (d) => capitalize(fmtMonthYear.format(d));
export const monthName = (d) => capitalize(fmtMonth.format(d));
export const longDate = (d) => fmtDayMonthYear.format(d);

export function weekTitle(monday) {
  const sunday = addDays(monday, 6);
  const start =
    monday.getMonth() === sunday.getMonth() ? String(monday.getDate()) : fmtDayMonth.format(monday);
  return `${start} – ${fmtDayMonthYear.format(sunday)}`;
}

export const shortDate = (d) => `${d.getDate()}.${pad(d.getMonth() + 1)}`;
