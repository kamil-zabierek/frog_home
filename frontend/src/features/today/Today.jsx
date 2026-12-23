import { useEffect, useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation, useChores, useDayInfo, useEvents, usePeople, useWeather } from "../../api/queries.js";
import { ONCE } from "../../lib/constants.js";
import { toIso } from "../../lib/dates.js";
import { eventTitle, timeLabel } from "../calendar/events.js";
import { round } from "../weather/weather.js";
import { describeWeather } from "../weather/weatherCodes.js";
import { choresForDay, fullDate, sunTimes } from "./today.js";

const TICK_MS = 30_000;
const NO_PERSON_COLOR = "#9e9e9e";

/** Bieżąca chwila odświeżana co pół minuty (zegar, zmiana dnia o północy). */
function useNow() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), TICK_MS);
    return () => clearInterval(id);
  }, []);
  return now;
}

function NameDays({ info }) {
  const [more, setMore] = useState(false);
  if (!info?.name_days.length) return null;
  return (
    <div className="today-namedays">
      <span className="today-label">🎉 Imieniny</span>
      <strong>{info.name_days.join(", ")}</strong>
      {info.name_days_other.length > 0 &&
        (more ? (
          <span className="muted today-namedays-more">oraz {info.name_days_other.join(", ")}</span>
        ) : (
          <button type="button" className="link-btn" onClick={() => setMore(true)}>
            i {info.name_days_other.length} innych
          </button>
        ))}
    </div>
  );
}

function TodayWeather({ weather, dayIso }) {
  if (!weather) return null;
  if (!weather.location) {
    return <p className="muted">Pogoda: lokalizacja nie jest ustawiona (zakładka Pogoda).</p>;
  }
  const { current, daily, location } = weather;
  const now = describeWeather(current.weather_code, current.is_day);
  const day = daily.find((d) => d.date === dayIso);
  const sun = sunTimes(daily, dayIso);
  return (
    <div className="card today-weather">
      <div className="today-weather-now">
        <span className="weather-now-icon">{now.icon}</span>
        <span className="today-temp">{round(current.temperature)}</span>
        <span className="weather-now-desc">
          <strong>{now.label}</strong>
          {day && (
            <span className="muted">
              {round(day.temperature_min)} / {round(day.temperature_max)} · 💧 {day.precipitation_probability ?? 0}% ·{" "}
              {day.precipitation_sum.toFixed(1)} mm
            </span>
          )}
          <span className="muted">📍 {location.name}</span>
        </span>
      </div>
      {sun && (
        <div className="today-sun">
          <span>
            🌅 Wschód <strong>{sun.sunrise}</strong>
          </span>
          <span>
            🌇 Zachód <strong>{sun.sunset}</strong>
          </span>
          <span className="muted">Dzień trwa {sun.length}</span>
        </div>
      )}
    </div>
  );
}

function ChoreRow({ chore, personColor, dayIso }) {
  const done = useApiMutation(() => api.post(`/chores/${chore.id}/done`));
  const markDone = () =>
    (chore.interval !== ONCE || window.confirm(`Wykonano „${chore.name}”? Czynność zniknie z listy.`)) && done.mutate();
  return (
    <li className={`today-item ${chore.due_date < dayIso ? "overdue" : ""}`} style={{ "--c": personColor }}>
      <button
        type="button"
        className="checkbox"
        onClick={markDone}
        disabled={done.isPending}
        aria-label={`Oznacz jako wykonane: ${chore.name}`}
        title="Oznacz jako wykonane"
      />
      <span className="today-item-text">
        <strong>{chore.name}</strong>
        <span className="muted">{chore.due_date < dayIso ? "zaległa" : chore.interval_label}</span>
      </span>
    </li>
  );
}

/** Ekran „Dziś”: data, święto, imieniny, słońce, pogoda oraz dzisiejsze wydarzenia i czynności. */
export default function Today({ onOpenCalendar, onOpenChores }) {
  const now = useNow();
  const dayIso = toIso(now);
  const { data: info } = useDayInfo(dayIso);
  const { data: weather } = useWeather();
  const { data: events = [] } = useEvents(dayIso, dayIso);
  const { data: chores = [] } = useChores();
  const { data: people = [] } = usePeople();
  const colorOf = (key) => people.find((p) => p.key === key)?.color ?? NO_PERSON_COLOR;

  const todayEvents = events.filter((ev) => ev.kind === "event");
  const todayChores = choresForDay(chores, dayIso);

  return (
    <section className="today">
      <div className="card today-head">
        <div className="today-date">
          <span className="today-clock">
            {String(now.getHours()).padStart(2, "0")}:{String(now.getMinutes()).padStart(2, "0")}
          </span>
          <h2>{fullDate(now)}</h2>
        </div>
        {info?.holidays.map((h) => (
          <div key={h} className="today-holiday">
            🇵🇱 {h} <span className="muted">· dzień wolny</span>
          </div>
        ))}
        <NameDays info={info} />
      </div>

      <TodayWeather weather={weather} dayIso={dayIso} />

      <div className="today-columns">
        <div className="card">
          <h3>
            <button type="button" className="link-btn today-section-link" onClick={onOpenCalendar}>
              📅 Wydarzenia dziś
            </button>
          </h3>
          {todayEvents.length === 0 ? (
            <p className="empty">Brak wydarzeń</p>
          ) : (
            <ul className="today-list">
              {todayEvents.map((ev) => (
                <li key={`${ev.id}-${ev.start_date}`} className="today-item" style={{ "--c": colorOf(ev.person) }}>
                  <span className="today-item-time">{timeLabel(ev, dayIso) || "cały dzień"}</span>
                  <span className="today-item-text">
                    <strong>{eventTitle(ev)}</strong>
                    {ev.note && <span className="muted">{ev.note}</span>}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="card">
          <h3>
            <button type="button" className="link-btn today-section-link" onClick={onOpenChores}>
              🧹 Czynności na dziś
            </button>
          </h3>
          {todayChores.length === 0 ? (
            <p className="empty">Nic do zrobienia 🎉</p>
          ) : (
            <ul className="today-list">
              {todayChores.map((c) => (
                <ChoreRow key={c.id} chore={c} personColor={colorOf(c.person)} dayIso={dayIso} />
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  );
}
