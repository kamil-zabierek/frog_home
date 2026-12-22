import { useEffect, useRef, useState } from "react";
import { usePolling } from "../usePolling.js";
import EventForm from "./EventForm.jsx";
import {
  WEEKDAYS,
  WEEKDAYS_SHORT,
  addDays,
  addMonths,
  fromIso,
  monthGridDays,
  monthName,
  monthTitle,
  shortDate,
  startOfWeek,
  toIso,
  weekTitle,
} from "../calendarDates.js";

const VIEWS = [
  { key: "year", label: "Rok" },
  { key: "month", label: "Miesiąc" },
  { key: "week", label: "Tydzień" },
];
const MAX_CHIPS = 3;

/** Zapamiętuje wartość w localStorage (widok, ukryte osoby) między wizytami. */
function useStored(key, initial) {
  const [value, setValue] = useState(() => {
    try {
      const raw = localStorage.getItem(key);
      return raw === null ? initial : JSON.parse(raw);
    } catch {
      return initial;
    }
  });
  useEffect(() => localStorage.setItem(key, JSON.stringify(value)), [key, value]);
  return [value, setValue];
}

const isNarrow = () => window.matchMedia("(max-width: 700px)").matches;

function visibleRange(view, cursor) {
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

/** Opis godzin wydarzenia w danym dniu (wydarzenia kilkudniowe: „od …” / „do …”). */
function timeLabel(ev, dayIso) {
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
  const label = timeLabel(ev, dayIso);
  if (!label) return "0";
  return `1${dayIso === ev.start_date ? ev.start_time : "00:00"}`;
}

export default function CalendarView({ onOpenChores, onChange }) {
  const { data: people } = usePolling("/calendar/people");
  const [view, setView] = useStored("calendar.view", "month");
  const [hidden, setHidden] = useStored("calendar.hiddenPeople", []);
  const [cursor, setCursor] = useState(() => new Date());
  // null = formularz zamknięty; {} / {start_date} = nowe; obiekt z id = edycja.
  const [editing, setEditing] = useState(null);
  const yearGridRef = useRef(null);

  // Po wejściu w widok roku przewiń do miesiąca kursora (na starcie: bieżący miesiąc).
  useEffect(() => {
    if (view !== "year") return;
    const card = yearGridRef.current?.children[cursor.getMonth()];
    card?.scrollIntoView({ block: "center" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view]);

  const [rangeStart, rangeEnd] = visibleRange(view, cursor);
  const { data: events, error, reload } = usePolling(
    `/events?start=${toIso(rangeStart)}&end=${toIso(rangeEnd)}`
  );

  const personMap = Object.fromEntries((people ?? []).map((p) => [p.key, p]));
  const todayIso = toIso(new Date());

  // Wydarzenia rozpisane na dni widocznego zakresu (kilkudniowe trafiają do każdego dnia).
  const byDay = {};
  for (const ev of events ?? []) {
    // Czynność bez kategorii jest widoczna zawsze.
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

  function shift(step) {
    if (view === "year") setCursor((c) => new Date(c.getFullYear() + step, c.getMonth(), 1));
    else if (view === "month") setCursor((c) => addMonths(c, step));
    else setCursor((c) => addDays(c, 7 * step));
  }

  function openWeek(day) {
    setCursor(day);
    setView("week");
  }

  function togglePerson(key) {
    setHidden((h) => (h.includes(key) ? h.filter((k) => k !== key) : [...h, key]));
  }

  const title =
    view === "year"
      ? String(cursor.getFullYear())
      : view === "month"
        ? monthTitle(cursor)
        : weekTitle(startOfWeek(cursor));

  const chipStyle = (ev) => ({ "--c": personMap[ev.person]?.color ?? "#9e9e9e" });
  const evKey = (ev) => `${ev.kind}-${ev.id}`;
  const evTitle = (ev) => (ev.kind === "chore" ? `🧹 ${ev.title}` : ev.title);
  // Termin czynności edytuje się w zakładce Czynności — tam przenosi kliknięcie.
  const openEvent = (ev) => (ev.kind === "chore" ? onOpenChores?.() : setEditing(ev));

  return (
    <section className="calendar">
      <div className="cal-header">
        <div className="cal-legend" aria-label="Legenda — kliknij, aby ukryć lub pokazać">
          {(people ?? []).map((p) => (
            <button
              key={p.key}
              type="button"
              className={`legend-item ${hidden.includes(p.key) ? "off" : ""}`}
              style={{ "--c": p.color }}
              onClick={() => togglePerson(p.key)}
              aria-pressed={!hidden.includes(p.key)}
              title={hidden.includes(p.key) ? "Pokaż" : "Ukryj"}
            >
              <span className="legend-dot" />
              {p.label}
            </button>
          ))}
        </div>

        <div className="cal-toolbar">
          <div className="cal-nav">
            <button type="button" className="btn nav-btn" onClick={() => shift(-1)} aria-label="Wstecz">
              ‹
            </button>
            <button type="button" className="btn nav-btn" onClick={() => setCursor(new Date())}>
              Dziś
            </button>
            <button type="button" className="btn nav-btn" onClick={() => shift(1)} aria-label="Dalej">
              ›
            </button>
          </div>
          <h2 className="cal-title">{title}</h2>
          <div className="segmented" role="tablist">
            {VIEWS.map((v) => (
              <button
                key={v.key}
                type="button"
                role="tab"
                aria-selected={view === v.key}
                className={view === v.key ? "active" : ""}
                onClick={() => setView(v.key)}
              >
                {v.label}
              </button>
            ))}
          </div>
          <button
            type="button"
            className="btn primary"
            onClick={() => setEditing({ start_date: toIso(view === "week" ? startOfWeek(cursor) : cursor) })}
          >
            + Dodaj
          </button>
        </div>
      </div>

      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}

      {view === "year" && (
        <div className="year-grid" ref={yearGridRef}>
          {Array.from({ length: 12 }, (_, m) => {
            const monthStart = new Date(cursor.getFullYear(), m, 1);
            return (
              <div key={m} className="mini-month card">
                <button
                  type="button"
                  className="mini-title"
                  onClick={() => {
                    setCursor(monthStart);
                    setView("month");
                  }}
                >
                  {monthName(monthStart)}
                </button>
                <div className="mini-grid">
                  {WEEKDAYS_SHORT.map((w) => (
                    <span key={w} className="mini-weekday">
                      {w[0]}
                    </span>
                  ))}
                  {monthGridDays(cursor.getFullYear(), m).map((d) => {
                    const iso = toIso(d);
                    if (d.getMonth() !== m) return <span key={iso} />;
                    const persons = [...new Set((byDay[iso] ?? []).map((e) => e.person))];
                    return (
                      <button
                        key={iso}
                        type="button"
                        className={`mini-day ${iso === todayIso ? "today" : ""}`}
                        onClick={() => openWeek(d)}
                        title={(byDay[iso] ?? []).map(evTitle).join(", ")}
                      >
                        {d.getDate()}
                        <span className="mini-dots">
                          {persons.slice(0, 3).map((p) => (
                            <span key={p} style={{ "--c": personMap[p]?.color }} />
                          ))}
                        </span>
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {view === "month" && (
        <div className="card month">
          <div className="month-grid">
            {WEEKDAYS_SHORT.map((w) => (
              <div key={w} className="month-weekday">
                {w}
              </div>
            ))}
            {monthGridDays(cursor.getFullYear(), cursor.getMonth()).map((d) => {
              const iso = toIso(d);
              const list = byDay[iso] ?? [];
              const outside = d.getMonth() !== cursor.getMonth();
              return (
                <div
                  key={iso}
                  className={`month-day ${outside ? "outside" : ""} ${iso === todayIso ? "today" : ""}`}
                  onClick={() => (isNarrow() ? openWeek(d) : setEditing({ start_date: iso }))}
                >
                  <button
                    type="button"
                    className="day-num"
                    onClick={(e) => {
                      e.stopPropagation();
                      openWeek(d);
                    }}
                    title="Pokaż tydzień"
                  >
                    {d.getDate()}
                  </button>
                  {list.slice(0, MAX_CHIPS).map((ev) => (
                    <button
                      key={evKey(ev)}
                      type="button"
                      className={`chip ${ev.kind}`}
                      style={chipStyle(ev)}
                      title={evTitle(ev)}
                      onClick={(e) => {
                        e.stopPropagation();
                        if (isNarrow()) openWeek(d);
                        else openEvent(ev);
                      }}
                    >
                      {timeLabel(ev, iso) && <span className="chip-time">{timeLabel(ev, iso)}</span>}
                      <span className="chip-title">{evTitle(ev)}</span>
                    </button>
                  ))}
                  {list.length > MAX_CHIPS && (
                    <button
                      type="button"
                      className="more"
                      onClick={(e) => {
                        e.stopPropagation();
                        openWeek(d);
                      }}
                    >
                      +{list.length - MAX_CHIPS} więcej
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {view === "week" && (
        <div className="week-grid">
          {Array.from({ length: 7 }, (_, i) => {
            const d = addDays(startOfWeek(cursor), i);
            const iso = toIso(d);
            const list = byDay[iso] ?? [];
            return (
              <div key={iso} className={`card week-day ${iso === todayIso ? "today" : ""}`}>
                <div className="week-day-head">
                  <span>
                    <strong>{WEEKDAYS[i]}</strong> <span className="muted">{shortDate(d)}</span>
                  </span>
                  <button
                    type="button"
                    className="icon-btn small"
                    onClick={() => setEditing({ start_date: iso })}
                    aria-label={`Dodaj wydarzenie: ${WEEKDAYS[i]} ${shortDate(d)}`}
                  >
                    +
                  </button>
                </div>
                {list.length === 0 && <p className="muted week-empty">Brak wydarzeń</p>}
                {list.map((ev) => (
                  <button
                    key={evKey(ev)}
                    type="button"
                    className={`week-event ${ev.kind}`}
                    style={chipStyle(ev)}
                    onClick={() => openEvent(ev)}
                  >
                    <span className="week-event-time">
                      {ev.kind === "chore" ? "termin czynności" : timeLabel(ev, iso) || "cały dzień"}
                    </span>
                    <span className="week-event-title">{evTitle(ev)}</span>
                    <span className="week-event-person">{personMap[ev.person]?.label ?? "Bez kategorii"}</span>
                    {ev.note && <span className="week-event-note">{ev.note}</span>}
                  </button>
                ))}
              </div>
            );
          })}
        </div>
      )}

      {editing && (
        <EventForm
          event={editing}
          people={people ?? []}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            reload();
            onChange?.(); // odśwież belkę przypomnień
          }}
        />
      )}
    </section>
  );
}
