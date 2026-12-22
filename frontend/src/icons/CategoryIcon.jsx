// Ikony kategorii produktów — płaskie, kolorowe SVG (viewBox 48x48).

const icons = {
  owoce: (
    <>
      <path d="M24 14c-3-6-9-7-12-6 1 4 5 7 12 6z" fill="#4caf50" />
      <path d="M24 16c0-4 1-8 4-10" stroke="#6d4c41" strokeWidth="2.5" fill="none" strokeLinecap="round" />
      <path d="M24 17c-4-3-14-3-15 8 0 10 7 17 11 17 2 0 3-1 4-1s2 1 4 1c4 0 11-7 11-17-1-11-11-11-15-8z" fill="#e53935" />
      <path d="M15 24c0-3 2-5 4-5" stroke="#ffcdd2" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    </>
  ),
  warzywa: (
    <>
      <path d="M30 14c2-6 7-8 10-8-1 4-4 8-10 8z" fill="#43a047" />
      <path d="M30 14c0-6-2-9-5-10 0 4 1 8 5 10z" fill="#66bb6a" />
      <path d="M31 13c3 3 4 6 2 8L12 42c-2 2-5-1-3-3l18-25c1-2 3-2 4-1z" fill="#fb8c00" />
      <path d="M20 26l4 3M16 32l3 2M24 20l3 2" stroke="#e65100" strokeWidth="2" strokeLinecap="round" />
    </>
  ),
  konserwy: (
    <>
      <path d="M10 12v24c0 3 6 5 14 5s14-2 14-5V12z" fill="#90a4ae" />
      <path d="M10 19c0 3 6 5 14 5s14-2 14-5v12c0 3-6 5-14 5s-14-2-14-5z" fill="#d32f2f" />
      <ellipse cx="24" cy="12" rx="14" ry="5" fill="#b0bec5" />
      <ellipse cx="24" cy="12" rx="10" ry="3" fill="#cfd8dc" />
      <circle cx="24" cy="29" r="4" fill="#ffeb3b" />
    </>
  ),
  napoje: (
    <>
      <rect x="20" y="4" width="8" height="5" rx="1.5" fill="#1565c0" />
      <path d="M20 9h8v4c4 3 6 6 6 10v18c0 2-1 3-3 3H17c-2 0-3-1-3-3V23c0-4 2-7 6-10z" fill="#81d4fa" />
      <path d="M14 26h20v10H14z" fill="#0288d1" />
      <path d="M18 18c1-2 2-3 3-3" stroke="#e1f5fe" strokeWidth="2" fill="none" strokeLinecap="round" />
    </>
  ),
  pieczywo: (
    <>
      <path d="M6 28c0-10 8-16 18-16s18 6 18 16c0 6-4 10-8 10H14c-4 0-8-4-8-10z" fill="#d7a35b" />
      <path d="M8 27c0-8 7-13 16-13s16 5 16 13" fill="#e8b96f" />
      <path d="M15 20l3 6M23 18l2 7M31 20l2 6" stroke="#a86b2d" strokeWidth="2.5" strokeLinecap="round" />
    </>
  ),
  makarony: (
    <>
      <ellipse cx="24" cy="36" rx="18" ry="6" fill="#eceff1" />
      <path d="M8 34c0-8 7-14 16-14s16 6 16 14" fill="#ffd54f" />
      <path d="M12 32c3-6 7-8 12-8M16 34c3-5 7-6 12-6s8 2 10 5M20 34c2-3 5-4 8-3" stroke="#f9a825" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M30 6l-4 22M36 8l-8 20" stroke="#8d6e63" strokeWidth="2.5" strokeLinecap="round" />
    </>
  ),
  maki: (
    <>
      <path d="M12 12l4-6h16l4 6z" fill="#d7ccc8" />
      <rect x="11" y="12" width="26" height="31" rx="3" fill="#f5f0e6" stroke="#bcaaa4" strokeWidth="1.5" />
      <path d="M24 20v16M24 24l-4-3M24 24l4-3M24 29l-4-3M24 29l4-3M24 34l-4-3M24 34l4-3" stroke="#f9a825" strokeWidth="2" strokeLinecap="round" />
    </>
  ),
  kawa_herbata: (
    <>
      <path d="M17 6c-2 3 2 4 0 7M24 5c-2 3 2 4 0 7M31 6c-2 3 2 4 0 7" stroke="#b0bec5" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M36 21h2c3 0 5 2 5 5s-2 5-5 5h-3" stroke="#8d6e63" strokeWidth="3.5" fill="none" />
      <path d="M8 18h28v10c0 8-6 13-14 13S8 36 8 28z" fill="#8d6e63" />
      <ellipse cx="22" cy="18" rx="14" ry="3" fill="#5d4037" />
      <ellipse cx="22" cy="43" rx="16" ry="2.5" fill="#d7ccc8" />
    </>
  ),
  nabial: (
    <>
      <path d="M17 4h12v6l5 7v24c0 2-1 3-3 3H15c-2 0-3-1-3-3V17l5-7z" fill="#e3f2fd" stroke="#90caf9" strokeWidth="1.5" />
      <rect x="17" y="3" width="12" height="4" rx="1" fill="#1e88e5" />
      <path d="M12 24h22v12H12z" fill="#1e88e5" />
      <path d="M19 30c2-3 6-3 8 0" stroke="#fff" strokeWidth="2" fill="none" strokeLinecap="round" />
    </>
  ),
  mieso: (
    <>
      <path d="M12 34l-5 6" stroke="#eceff1" strokeWidth="5" strokeLinecap="round" />
      <circle cx="6" cy="41" r="3.5" fill="#eceff1" />
      <path d="M10 22c0-9 8-14 17-13 9 1 14 8 12 17-2 8-10 12-17 11-7-1-12-6-12-15z" fill="#e57373" />
      <path d="M14 22c0-6 6-10 13-9 7 1 10 6 9 12-1 6-7 9-12 8-6-1-10-5-10-11z" fill="#ef5350" />
      <ellipse cx="27" cy="22" rx="4" ry="3" fill="#ffcdd2" />
    </>
  ),
  mrozonki: (
    <>
      <circle cx="24" cy="24" r="21" fill="#e1f5fe" />
      <g stroke="#0288d1" strokeLinecap="round" fill="none">
        <path d="M24 8v32M10 16l28 16M10 32l28-16" strokeWidth="3" />
        <path d="M20 10l4 4 4-4M20 38l4-4 4 4M11 21l5-1-1-5M37 27l-5 1 1 5M11 27l5 1-1 5M37 21l-5-1 1-5" strokeWidth="2" />
      </g>
    </>
  ),
  ryby: (
    <>
      <path d="M6 24c6-10 18-13 28-6l8-6v24l-8-6C24 37 12 34 6 24z" fill="#4fc3f7" />
      <path d="M6 24c6 6 16 9 28 6" fill="#0288d1" opacity=".5" />
      <circle cx="14" cy="22" r="2.5" fill="#01579b" />
      <path d="M22 17c2 3 2 11 0 14" stroke="#0277bd" strokeWidth="2" fill="none" strokeLinecap="round" />
    </>
  ),
  cukierki: (
    <>
      <path d="M14 24l-9-8v16z" fill="#f06292" />
      <path d="M34 24l9-8v16z" fill="#f06292" />
      <circle cx="24" cy="24" r="11" fill="#ec407a" />
      <path d="M17 17c4 2 10 12 14 14M24 13c0 6 3 16 9 18" stroke="#fff" strokeWidth="2.5" fill="none" strokeLinecap="round" />
    </>
  ),
  chemia: (
    <>
      <path d="M18 6h10l6 5-4 2h-4v4h-6z" fill="#7e57c2" />
      <path d="M17 17h12c4 3 6 7 6 11v13c0 2-1 3-3 3H14c-2 0-3-1-3-3V28c0-4 2-8 6-11z" fill="#b39ddb" />
      <path d="M11 28h24v9H11z" fill="#7e57c2" />
      <circle cx="40" cy="8" r="2" fill="#81d4fa" />
      <circle cx="43" cy="14" r="1.5" fill="#81d4fa" />
      <circle cx="38" cy="15" r="1.2" fill="#81d4fa" />
    </>
  ),
  inne: (
    <>
      <path d="M16 14c0-6 4-10 8-10s8 4 8 10" stroke="#2e7d32" strokeWidth="3" fill="none" />
      <path d="M8 14h32l-3 26c0 2-2 4-4 4H15c-2 0-4-2-4-4z" fill="#66bb6a" />
      <path d="M20 29h8M24 25v8" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
    </>
  ),
};

export default function CategoryIcon({ category, size = 32 }) {
  return (
    <svg viewBox="0 0 48 48" width={size} height={size} aria-hidden="true" className="category-icon">
      {icons[category] ?? icons.inne}
    </svg>
  );
}
