import { useState } from "react";
import { useWeather } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import LocationPicker from "./LocationPicker.jsx";
import PrecipitationChart from "./PrecipitationChart.jsx";
import { dayLabel, hourOf, rainSummary, round } from "./weather.js";
import { describeWeather } from "./weatherCodes.js";

export default function Weather({ user }) {
  const { data, error } = useWeather();
  const [picking, setPicking] = useState(false);

  if (error) return <ErrorMessage error={error} prefix="Nie udało się pobrać pogody" />;
  if (!data) return <p className="muted">Ładowanie pogody…</p>;

  if (!data.location || picking) {
    if (!user.is_admin) {
      return <div className="card">Lokalizacja pogody nie jest jeszcze ustawiona — poproś administratora.</div>;
    }
    return (
      <LocationPicker onSaved={() => setPicking(false)} onCancel={data.location ? () => setPicking(false) : null} />
    );
  }

  const { current, hourly, daily, location } = data;
  const now = describeWeather(current.weather_code, current.is_day);
  const weekMin = Math.min(...daily.map((d) => d.temperature_min));
  const weekMax = Math.max(...daily.map((d) => d.temperature_max));
  const span = Math.max(1, weekMax - weekMin);

  return (
    <section className="weather">
      {/* 1. Teraz */}
      <div className="card weather-now">
        <div className="weather-now-main">
          <span className="weather-now-icon">{now.icon}</span>
          <span className="weather-now-temp">{round(current.temperature)}</span>
          <span className="weather-now-desc">
            <strong>{now.label}</strong>
            <span className="muted">
              Odczuwalna {round(current.apparent_temperature)} · wiatr {Math.round(current.wind_speed)} km/h ·
              wilgotność {current.humidity}%
            </span>
          </span>
        </div>
        <div className="weather-place">
          📍 {location.name}
          {location.region && <span className="muted"> · {location.region}</span>}
          {user.is_admin && (
            <button className="btn small" onClick={() => setPicking(true)}>
              Zmień
            </button>
          )}
        </div>
      </div>

      {/* 2. Prognoza dzienna (godzinowa) */}
      <div className="card">
        <h3>Najbliższe 24 godziny</h3>
        <div className="hourly">
          {hourly.slice(0, 24).map((x) => {
            const d = describeWeather(x.weather_code, x.is_day);
            return (
              <div key={x.time} className="hour" title={d.label}>
                <span className="muted">{hourOf(x.time)}</span>
                <span className="hour-icon">{d.icon}</span>
                <strong>{round(x.temperature)}</strong>
                <span className="hour-rain">{x.precipitation_probability ?? 0}%</span>
              </div>
            );
          })}
        </div>
      </div>

      {/* 3. Prognoza tygodniowa */}
      <div className="card">
        <h3>Prognoza na 7 dni</h3>
        <ul className="list week-forecast">
          {daily.map((d) => {
            const w = describeWeather(d.weather_code);
            const left = ((d.temperature_min - weekMin) / span) * 100;
            const width = ((d.temperature_max - d.temperature_min) / span) * 100;
            return (
              <li key={d.date} className="day-row">
                <span className="day-name">{dayLabel(d.date)}</span>
                <span className="day-icon" title={w.label}>
                  {w.icon}
                </span>
                <span className="day-desc muted">{w.label}</span>
                <span className="day-temps">
                  <span className="muted">{round(d.temperature_min)}</span>
                  <span className="temp-bar">
                    <span style={{ left: `${left}%`, width: `${Math.max(width, 4)}%` }} />
                  </span>
                  <strong>{round(d.temperature_max)}</strong>
                </span>
                <span className="day-rain">
                  💧 {d.precipitation_probability ?? 0}% · {d.precipitation_sum.toFixed(1)} mm
                </span>
              </li>
            );
          })}
        </ul>
      </div>

      {/* 4. Prognoza opadów */}
      <div className="card">
        <h3>Opady — najbliższe 48 godzin</h3>
        <p className="weather-rain-summary">{rainSummary(hourly)}</p>
        <PrecipitationChart hourly={hourly} />
        <p className="muted precip-legend">Wysokość słupka: szansa opadów (%). Ciemniejszy kolor: więcej mm.</p>
      </div>

      <p className="muted weather-credit">
        Dane:{" "}
        <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">
          Open-Meteo.com
        </a>{" "}
        (CC BY 4.0)
      </p>
    </section>
  );
}
