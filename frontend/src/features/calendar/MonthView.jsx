import { WEEKDAYS_SHORT, monthGridDays, toIso } from "../../lib/dates.js";
import { eventKey, eventTitle, timeLabel } from "./events.js";

const MAX_CHIPS = 3;
const isNarrow = () => window.matchMedia("(max-width: 700px)").matches;

/**
 * Miesiąc: dni z wydarzeniami. Na szerokim ekranie kliknięcie dnia dodaje wydarzenie, a wydarzenia —
 * otwiera je; na telefonie (same kolorowe paski) dotknięcie dnia otwiera jego tydzień.
 */
export default function MonthView({ cursor, byDay, todayIso, chipStyle, onOpenWeek, onOpenEvent, onAdd }) {
  const stop = (handler) => (e) => {
    e.stopPropagation();
    handler();
  };

  return (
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
              onClick={() => (isNarrow() ? onOpenWeek(d) : onAdd(iso))}
            >
              <button type="button" className="day-num" onClick={stop(() => onOpenWeek(d))} title="Pokaż tydzień">
                {d.getDate()}
              </button>
              {list.slice(0, MAX_CHIPS).map((ev) => (
                <button
                  key={eventKey(ev)}
                  type="button"
                  className={`chip ${ev.kind}`}
                  style={chipStyle(ev)}
                  title={eventTitle(ev)}
                  onClick={stop(() => (isNarrow() ? onOpenWeek(d) : onOpenEvent(ev)))}
                >
                  {timeLabel(ev, iso) && <span className="chip-time">{timeLabel(ev, iso)}</span>}
                  <span className="chip-title">{eventTitle(ev)}</span>
                </button>
              ))}
              {list.length > MAX_CHIPS && (
                <button type="button" className="more" onClick={stop(() => onOpenWeek(d))}>
                  +{list.length - MAX_CHIPS} więcej
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
