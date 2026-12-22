import { WEEKDAYS, addDays, shortDate, startOfWeek, toIso } from "../../lib/dates.js";
import { eventKey, eventTitle, timeLabel } from "./events.js";

/** Tydzień: dni z pełnymi opisami wydarzeń (na telefonie jeden pod drugim). */
export default function WeekView({ cursor, byDay, personMap, todayIso, chipStyle, onOpenEvent, onAdd }) {
  const monday = startOfWeek(cursor);
  return (
    <div className="week-grid">
      {WEEKDAYS.map((weekday, i) => {
        const d = addDays(monday, i);
        const iso = toIso(d);
        const list = byDay[iso] ?? [];
        return (
          <div key={iso} className={`card week-day ${iso === todayIso ? "today" : ""}`}>
            <div className="week-day-head">
              <span>
                <strong>{weekday}</strong> <span className="muted">{shortDate(d)}</span>
              </span>
              <button
                type="button"
                className="icon-btn small"
                onClick={() => onAdd(iso)}
                aria-label={`Dodaj wydarzenie: ${weekday} ${shortDate(d)}`}
              >
                +
              </button>
            </div>
            {list.length === 0 && <p className="muted week-empty">Brak wydarzeń</p>}
            {list.map((ev) => (
              <button
                key={eventKey(ev)}
                type="button"
                className={`week-event ${ev.kind}`}
                style={chipStyle(ev)}
                onClick={() => onOpenEvent(ev)}
              >
                <span className="week-event-time">
                  {ev.kind === "chore" ? "termin czynności" : timeLabel(ev, iso) || "cały dzień"}
                </span>
                <span className="week-event-title">{eventTitle(ev)}</span>
                <span className="week-event-person">{personMap[ev.person]?.label ?? "Bez kategorii"}</span>
                {ev.note && <span className="week-event-note">{ev.note}</span>}
              </button>
            ))}
          </div>
        );
      })}
    </div>
  );
}
