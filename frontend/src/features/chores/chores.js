import { addDays, toIso } from "../../lib/dates.js";
import { ONCE } from "../../lib/constants.js";

export const FILTERS = [
  { key: "upcoming", label: "Najbliższe" },
  { key: "recurring", label: "Cykliczne" },
  { key: "all", label: "Wszystkie" },
];

export const EMPTY_TEXT = {
  upcoming: "Nic do zrobienia w najbliższym tygodniu 🎉",
  recurring: "Brak czynności cyklicznych.",
  all: "Brak czynności.",
};

const UPCOMING_DAYS = 7;

/** Najbliższe: termin w ciągu tygodnia (także po terminie) albo jednorazowe bez terminu. */
function isUpcoming(chore, horizonIso) {
  if (chore.due_date === null) return chore.interval === ONCE;
  return !chore.done && chore.due_date <= horizonIso;
}

/** Czynności widoczne w filtrze; „Najbliższe” od najpilniejszych, jednorazowe bez terminu na końcu. */
export function visibleChores(chores, filter, today = new Date()) {
  if (filter === "recurring") return chores.filter((c) => c.interval !== ONCE);
  if (filter !== "upcoming") return chores;
  const horizon = toIso(addDays(today, UPCOMING_DAYS));
  return chores
    .filter((c) => isUpcoming(c, horizon))
    .sort((a, b) => (a.due_date ?? "9999").localeCompare(b.due_date ?? "9999"));
}

/** Pola formularza czynności (edytor i okno dodawania). Termin "" = liczony z interwału. */
export const formFromChore = (chore) => ({
  name: chore.name,
  interval: chore.interval,
  due: chore.due_manual ? chore.due_date : "",
  person: chore.person ?? null,
  inCalendar: chore.in_calendar,
  reminder: chore.reminder_days ?? null,
});

export const emptyForm = () => ({ name: "", interval: "", due: "", person: null, inCalendar: false, reminder: null });

export const formToPayload = (form) => ({
  name: form.name.trim(),
  interval: form.interval,
  due_date: form.due || null,
  person: form.person,
  in_calendar: form.inCalendar,
  reminder_days: form.reminder,
});

/** Tylko zmienione pola (PATCH); pusty obiekt = brak zmian. */
export function choreChanges(chore, form) {
  const before = formToPayload(formFromChore(chore));
  const after = formToPayload(form);
  return Object.fromEntries(Object.entries(after).filter(([key, value]) => value !== before[key]));
}

const dateFmt = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric" });
export const formatDate = (iso) => (iso ? dateFmt.format(new Date(`${iso}T12:00:00`)) : "—");
