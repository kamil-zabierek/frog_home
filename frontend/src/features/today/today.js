// Ekran „Dziś”: czyste funkcje pomocnicze (testy w today.test.js).

const capitalize = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const fmtFullDate = new Intl.DateTimeFormat("pl-PL", {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});

/** „Środa, 23 grudnia 2026”. */
export const fullDate = (d) => capitalize(fmtFullDate.format(d));

const minutesOf = (iso) => Number(iso.slice(11, 13)) * 60 + Number(iso.slice(14, 16));

/** Wschód i zachód słońca z prognozy dziennej (Open-Meteo, czas lokalny); null = brak danych na ten dzień. */
export function sunTimes(daily, dayIso) {
  const day = daily?.find((d) => d.date === dayIso);
  if (!day?.sunrise || !day?.sunset) return null;
  const length = minutesOf(day.sunset) - minutesOf(day.sunrise);
  return {
    sunrise: day.sunrise.slice(11, 16),
    sunset: day.sunset.slice(11, 16),
    length: `${Math.floor(length / 60)} h ${length % 60} min`,
  };
}

/** Czynności na dziś: niewykonane z terminem dziś lub wcześniej; najpierw zaległe (najstarsze). */
export function choresForDay(chores, dayIso) {
  return chores
    .filter((c) => !c.done && c.due_date && c.due_date <= dayIso)
    .sort((a, b) => a.due_date.localeCompare(b.due_date));
}
