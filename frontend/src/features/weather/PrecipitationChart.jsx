import { hourOf } from "./weather.js";

/** Słupki szansy opadów na najbliższe godziny; ciemniejszy kolor = więcej mm. */
export default function PrecipitationChart({ hourly }) {
  const w = 12;
  const h = 100;
  const maxMm = Math.max(1, ...hourly.map((x) => x.precipitation));
  return (
    <svg
      className="precip-chart"
      viewBox={`0 0 ${hourly.length * w} ${h + 18}`}
      preserveAspectRatio="none"
      role="img"
      aria-label="Szansa opadów w kolejnych godzinach"
    >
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
