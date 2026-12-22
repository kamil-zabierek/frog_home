import { useEffect, useRef } from "react";
import { WEEKDAYS_SHORT, monthGridDays, monthName, toIso } from "../../lib/dates.js";
import { eventTitle } from "./events.js";

/** Rok: 12 małych miesięcy z kropkami w kolorach osób; dzień otwiera tydzień, nazwa — miesiąc. */
export default function YearView({ cursor, byDay, personMap, todayIso, onOpenMonth, onOpenWeek }) {
  const gridRef = useRef(null);
  const year = cursor.getFullYear();

  // Po wejściu w widok roku przewiń do miesiąca kursora (na starcie: bieżący miesiąc).
  useEffect(() => {
    gridRef.current?.children[cursor.getMonth()]?.scrollIntoView({ block: "center" });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- tylko przy wejściu w widok
  }, []);

  return (
    <div className="year-grid" ref={gridRef}>
      {Array.from({ length: 12 }, (_, m) => {
        const monthStart = new Date(year, m, 1);
        return (
          <div key={m} className="mini-month card">
            <button type="button" className="mini-title" onClick={() => onOpenMonth(monthStart)}>
              {monthName(monthStart)}
            </button>
            <div className="mini-grid">
              {WEEKDAYS_SHORT.map((w) => (
                <span key={w} className="mini-weekday">
                  {w[0]}
                </span>
              ))}
              {monthGridDays(year, m).map((d) => {
                const iso = toIso(d);
                if (d.getMonth() !== m) return <span key={iso} />;
                const list = byDay[iso] ?? [];
                const persons = [...new Set(list.map((e) => e.person))];
                return (
                  <button
                    key={iso}
                    type="button"
                    className={`mini-day ${iso === todayIso ? "today" : ""}`}
                    onClick={() => onOpenWeek(d)}
                    title={list.map(eventTitle).join(", ")}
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
  );
}
