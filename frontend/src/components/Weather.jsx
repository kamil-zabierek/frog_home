import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import { describeWeather } from "../weatherCodes.js";
import { WEEKDAYS_SHORT, fromIso, shortDate, toIso } from "../calendarDates.js";

const round = (t) => `${Math.round(t)}°`;
const hourOf = (iso) => iso.slice(11, 16);

function dayLabel(iso) {
  const today = new Date();
  const d = fromIso(iso);
  if (iso === toIso(today)) return "Dziś";
  const tomorrow = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1);
  if (iso === toIso(tomorrow)) return "Jutro";
  return `${WEEKDAYS_SHORT[(d.getDay() + 6) % 7]} ${shortDate(d)}`;
}

/** Wyszukiwanie miejscowości i zapis lokalizacji (tylko administrator). */
function LocationPicker({ onSaved, onCancel }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);

  async function search(e) {
    e.preventDefault();
    setError(null);
    try {
      setResults(await api.get(`/weather/search?q=${encodeURIComponent(query.trim())}`));
    } catch (err) {
      setError(err.message);
    }
  }

  async function choose(loc) {
    try {
      await api.put("/weather/location", loc);
      onSaved();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="card weather-picker">
      <h3>Lokalizacja pogody</h3>
      <form className="add-row" onSubmit={search}>
        <input
          className="input"
          placeholder="Wpisz miejscowość, np. Kraków"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus
        />
        <button className="btn primary" disabled={query.trim().length < 2}>
          Szukaj
        </button>
        {onCancel && (
          <button type="button" className="btn" onClick={onCancel}>
            Anuluj
          </button>
        )}
      </form>
      {error && <div className="error">{error}</div>}
      {results && results.length === 0 && <p className="muted">Nic nie znaleziono.</p>}
      {results && results.length > 0 && (
        <ul className="list">
          {results.map((r) => (
            <li key={`${r.latitude},${r.longitude}`} className="list-item">
              <span className="item-main static">
                <strong>{r.name}</strong>
                <span className="muted">{r.region}</span>
              </span>
              <button className="btn small" onClick={() => choose(r)}>
                Wybierz
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Słupki szansy opadów na najbliższe godziny; ciemniejszy kolor = więcej mm. */
function PrecipitationChart({ hourly }) {
  const w = 12;
  const h = 100;
  const maxMm = Math.max(1, ...hourly.map((x) => x.precipitation));
  return (
    <svg className="precip-chart" viewBox={`0 0 ${hourly.length * w} ${h + 18}`} preserveAspectRatio="none" role="img"
      aria-label="Szansa opadów w kolejnych godzinach">
      {[25, 50, 75].map((p) => (
        <line key={p} x1="0" x2={hourly.length * w} y1={h - p} y2={h - p} className="precip-grid" />
      ))}
      {hourly.map((x, i) => {
        const prob = x.precipitation_probability ?? 0;
        return (
          <g key={x.time}>
            <rect
              x={i * w + 1.5}
              y={h - prob}
              width={w - 3}
              height={Math.max(prob, 0.5)}
              rx="2"
              fill="#1e88e5"
              fillOpacity={0.25 + 0.75 * Math.min(1, x.precipitation / maxMm)}
            >
              <title>{`${hourOf(x.time)} · ${prob}% · ${x.precipitation} mm`}</title>
            </rect>
            {i % 6 === 0 && (
              // Pierwsza etykieta od lewej krawędzi, żeby nie była ucięta.
              <text
                x={i === 0 ? 1 : i * w + w / 2}
                y={h + 14}
                className="precip-label"
                textAnchor={i === 0 ? "start" : "middle"}
              >
                {hourOf(x.time)}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

function rainSummary(hourly) {
  const wet = hourly.find((x) => x.precipitation >= 0.1 || (x.precipitation_probability ?? 0) >= 50);
  if (!wet) return "Bez opadów w ciągu najbliższych 48 godzin.";
  const when = `${dayLabel(wet.time.slice(0, 10)).toLowerCase()} ok. ${hourOf(wet.time)}`;
  const total = hourly.reduce((s, x) => s + x.precipitation, 0);
  return `Opady możliwe od: ${when} (${wet.precipitation_probability ?? 0}%). Suma w 48 h: ${total.toFixed(1)} mm.`;
}

export default function Weather({ user }) {
  const { data, error, reload } = usePolling("/weather");
  const [picking, setPicking] = useState(false);

  const saved = () => {
    setPicking(false);
    reload();
  };

  if (error) return <div className="error">Nie udało się pobrać pogody: {error}</div>;
  if (!data) return <p className="muted">Ładowanie pogody…</p>;

  if (!data.location || picking) {
    if (!user.is_admin) {
      return <div className="card">Lokalizacja pogody nie jest jeszcze ustawiona — poproś administratora.</div>;
    }
    return <LocationPicker onSaved={saved} onCancel={data.location ? () => setPicking(false) : null} />;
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
        Dane: <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo.com</a> (CC BY 4.0)
      </p>
    </section>
  );
}
