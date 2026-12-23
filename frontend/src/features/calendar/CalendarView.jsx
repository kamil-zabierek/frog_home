import { useState } from "react";
import { useEvents, usePeople } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Segmented from "../../components/Segmented.jsx";
import { monthTitle, startOfWeek, toIso, weekTitle } from "../../lib/dates.js";
import { useStored } from "../../lib/useStored.js";
import EventForm from "./EventForm.jsx";
import EventList from "./EventList.jsx";
import { VIEWS, eventsByDay, seriesOf, shiftCursor, visibleRange } from "./events.js";
import MonthView from "./MonthView.jsx";
import WeekView from "./WeekView.jsx";
import YearView from "./YearView.jsx";

const NO_PERSON_COLOR = "#9e9e9e";

export default function CalendarView({ onOpenChores }) {
  const { data: people = [] } = usePeople();
  const [view, setView] = useStored("calendar.view", "month");
  const [hidden, setHidden] = useStored("calendar.hiddenPeople", []);
  const [cursor, setCursor] = useState(() => new Date());
  // null = formularz zamknięty; { start_date } = nowe; wydarzenie z id = edycja.
  const [editing, setEditing] = useState(null);

  const range = visibleRange(view, cursor);
  const { data: events = [], error } = useEvents(toIso(range[0]), toIso(range[1]));
  const byDay = eventsByDay(events, range, hidden);
  const personMap = Object.fromEntries(people.map((p) => [p.key, p]));

  const isList = view === "list";
  const title = isList
    ? "Wydarzenia"
    : view === "year"
      ? String(cursor.getFullYear())
      : view === "month"
        ? monthTitle(cursor)
        : weekTitle(startOfWeek(cursor));

  const togglePerson = (key) => setHidden((h) => (h.includes(key) ? h.filter((k) => k !== key) : [...h, key]));
  const open = (nextView) => (day) => {
    setCursor(day);
    setView(nextView);
  };
  const common = {
    cursor,
    byDay,
    personMap,
    todayIso: toIso(new Date()),
    chipStyle: (ev) => ({ "--c": personMap[ev.person]?.color ?? NO_PERSON_COLOR }),
    // Termin czynności edytuje się w zakładce Czynności — tam przenosi kliknięcie.
    // Wydarzenie cykliczne edytuje się całą serią.
    onOpenEvent: (ev) => (ev.kind === "chore" ? onOpenChores() : setEditing(seriesOf(ev))),
    onOpenWeek: open("week"),
    onAdd: (iso) => setEditing({ start_date: iso }),
  };

  return (
    <section className="calendar">
      <div className="cal-header">
        <div className="cal-legend" aria-label="Legenda — kliknij, aby ukryć lub pokazać">
          {people.map((p) => (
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
          {!isList && (
            <div className="cal-nav">
              <button
                type="button"
                className="btn nav-btn"
                onClick={() => setCursor((c) => shiftCursor(view, c, -1))}
                aria-label="Wstecz"
              >
                ‹
              </button>
              <button type="button" className="btn nav-btn" onClick={() => setCursor(new Date())}>
                Dziś
              </button>
              <button
                type="button"
                className="btn nav-btn"
                onClick={() => setCursor((c) => shiftCursor(view, c, 1))}
                aria-label="Dalej"
              >
                ›
              </button>
            </div>
          )}
          <h2 className="cal-title">{title}</h2>
          <Segmented options={VIEWS} value={view} onChange={setView} />
          <button
            type="button"
            className="btn primary"
            onClick={() => common.onAdd(toIso(isList ? new Date() : view === "week" ? startOfWeek(cursor) : cursor))}
          >
            + Dodaj
          </button>
        </div>
      </div>

      <ErrorMessage error={error} prefix="Brak połączenia z serwerem" />

      {view === "year" && <YearView {...common} onOpenMonth={open("month")} />}
      {view === "month" && <MonthView {...common} />}
      {view === "week" && <WeekView {...common} />}
      {isList && <EventList {...common} hidden={hidden} />}

      {editing && <EventForm event={editing} people={people} onClose={() => setEditing(null)} />}
    </section>
  );
}
