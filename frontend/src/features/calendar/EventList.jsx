import { useEventList } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Segmented from "../../components/Segmented.jsx";
import { WEEKDAYS_SHORT, fromIso, shortDate } from "../../lib/dates.js";
import { useStored } from "../../lib/useStored.js";
import { REPEAT_FILTERS, filterEventList, timeLabel } from "./events.js";

function dateLabel(ev) {
  const start = fromIso(ev.start_date);
  const label = `${WEEKDAYS_SHORT[(start.getDay() + 6) % 7]} ${shortDate(start)}.${start.getFullYear()}`;
  return ev.end_date === ev.start_date ? label : `${label} – ${shortDate(fromIso(ev.end_date))}`;
}

/**
 * Lista wydarzeń posortowana wg daty; cykliczne raz, z najbliższym wystąpieniem.
 * Kategorie filtruje legenda kalendarza (`hidden`), tu — powtarzanie i minione.
 */
export default function EventList({ hidden, personMap, todayIso, chipStyle, onOpenEvent }) {
  const { data: events = [], error } = useEventList();
  const [repeat, setRepeat] = useStored("calendar.list.repeat", "all");
  const [showPast, setShowPast] = useStored("calendar.list.past", false);
  const shown = filterEventList(events, { hidden, repeat, showPast });

  return (
    <div className="event-list">
      <div className="event-list-filters">
        <Segmented options={REPEAT_FILTERS} value={repeat} onChange={setRepeat} label="Powtarzanie" />
        <label className="check">
          <input type="checkbox" checked={showPast} onChange={(e) => setShowPast(e.target.checked)} />
          Pokaż minione
        </label>
      </div>

      <ErrorMessage error={error} prefix="Brak połączenia z serwerem" />

      <div className="card">
        {shown.length === 0 && <p className="empty">Brak wydarzeń</p>}
        {shown.map((ev) => (
          <button
            key={ev.id}
            type="button"
            className={`event-row ${ev.past ? "past" : ""} ${ev.start_date <= todayIso && ev.end_date >= todayIso ? "today" : ""}`}
            style={chipStyle(ev)}
            onClick={() => onOpenEvent(ev)}
          >
            <span className="event-row-date">
              {dateLabel(ev)}
              <span className="event-row-time">{timeLabel(ev, ev.start_date) || "cały dzień"}</span>
            </span>
            <span className="event-row-main">
              <span className="event-row-title">{ev.title}</span>
              {ev.note && <span className="event-row-note">{ev.note}</span>}
            </span>
            <span className="event-row-meta">
              <span className="event-row-person">
                <span className="legend-dot" />
                {personMap[ev.person]?.label ?? ev.person}
              </span>
              {ev.recurrence && <span className="event-row-repeat">🔁 {ev.recurrence_label}</span>}
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
