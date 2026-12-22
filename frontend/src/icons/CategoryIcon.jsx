// Ikony kategorii produktów — płaskie, kolorowe SVG (viewBox 48x48).

const icons = {
  owoce: (
    <>
      <path d="M5 13c3 12 17 16 30 8l3-3c0 2-1 4-3 6-10 10-26 9-31-2-1-3-1-6 1-9z" fill="#fdd835" />
      <path d="M5 13c2 8 10 12 18 12" stroke="#f9a825" strokeWidth="1.5" fill="none" strokeLinecap="round" />
      <path d="M5 13l-1-3M38 18l2-2" stroke="#6d4c41" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M35 18c-3 0-4 3-4 6 0 3-5 6-5 11 0 5 4 9 9 9s9-4 9-9c0-5-5-8-5-11 0-3-1-6-4-6z" fill="#c0ca33" />
      <path d="M35 18c0-2 1-4 2-5" stroke="#6d4c41" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M30 34c0-2 1-4 3-5" stroke="#f0f4c3" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M17 27c-1-3 1-6 4-7" stroke="#6d4c41" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M18 24c1-3 5-4 8-3-1 3-5 4-8 3z" fill="#4caf50" />
      <path d="M17 28c-3-2-11-2-11 7 0 7 5 12 8 12 1 0 2-1 3-1s2 1 3 1c3 0 8-5 8-12 0-9-8-9-11-7z" fill="#e53935" />
      <path d="M10 33c0-2 1-3 3-3" stroke="#ffcdd2" strokeWidth="2" fill="none" strokeLinecap="round" />
    </>
  ),
  warzywa: (
    <>
      <path d="M31 26c-1-8-4-15-9-21 6 4 10 12 11 21z" fill="#2e7d32" />
      <path d="M37 26c1-8 4-15 9-21-6 4-10 12-11 21z" fill="#388e3c" />
      <path d="M32 26c-1-9 0-17 2-24 2 7 3 15 2 24z" fill="#43a047" />
      <rect x="30" y="23" width="8" height="21" rx="3" fill="#f1f8e9" stroke="#c5e1a5" strokeWidth="1" />
      <path d="M30 26c0-2 1-3 3-3h2c2 0 3 1 3 3v6h-8z" fill="#aed581" />
      <path d="M31 44l-2 3M34 44v3M37 44l2 3" stroke="#bcaaa4" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M18 11c-1-4 0-7 2-9 1 3 0 6-2 9z" fill="#43a047" />
      <path d="M19 12c2-3 5-5 9-5-1 3-5 5-9 5z" fill="#66bb6a" />
      <path d="M16 11c-3-2-7-2-9-1 2 2 6 3 9 1z" fill="#2e7d32" />
      <path d="M16 11c4 0 7 3 6 7L10 43c-1 2-4 1-4-1l5-27c1-3 3-4 5-4z" fill="#fb8c00" />
      <path d="M13 20l4 1M11 28l4 1M9 36l3 1" stroke="#e65100" strokeWidth="2" strokeLinecap="round" />
    </>
  ),
  konserwy: (
    <>
      <rect x="25" y="6" width="18" height="6" rx="2" fill="#e53935" />
      <path d="M26 12h16c2 0 3 2 3 4v24c0 3-2 5-5 5H28c-3 0-5-2-5-5V16c0-2 1-4 3-4z" fill="#e3f2fd" stroke="#90caf9" strokeWidth="1.5" />
      <path d="M24 22h20v14H24z" fill="#ef5350" opacity=".85" />
      <rect x="27" y="25" width="14" height="8" rx="1.5" fill="#fff8e1" />
      <path d="M30 29h8" stroke="#c62828" strokeWidth="2" strokeLinecap="round" />
      <path d="M27 16v4" stroke="#fff" strokeWidth="2" strokeLinecap="round" />
      <path d="M3 22v18c0 2 5 4 11 4s11-2 11-4V22z" fill="#90a4ae" />
      <path d="M3 27c0 2 5 4 11 4s11-2 11-4v9c0 2-5 4-11 4s-11-2-11-4z" fill="#43a047" />
      <ellipse cx="14" cy="22" rx="11" ry="4" fill="#b0bec5" />
      <ellipse cx="14" cy="22" rx="8" ry="2.5" fill="#cfd8dc" />
      <circle cx="14" cy="34" r="3" fill="#ffeb3b" />
    </>
  ),
  przyprawy: (
    <>
      <path d="M8 18c0-4 3-8 7-8s7 4 7 8z" fill="#cfd8dc" />
      <circle cx="12" cy="14" r="1" fill="#607d8b" />
      <circle cx="15" cy="12.5" r="1" fill="#607d8b" />
      <circle cx="18" cy="14" r="1" fill="#607d8b" />
      <circle cx="15" cy="15.5" r="1" fill="#607d8b" />
      <rect x="7" y="17" width="16" height="3" rx="1" fill="#90a4ae" />
      <path d="M8 20h14l1 20c0 2-2 4-4 4h-8c-2 0-4-2-4-4z" fill="#f5f5f5" stroke="#b0bec5" strokeWidth="1.5" />
      <path d="M8.5 30h13.5l.5 10c0 2-2 3-3 3h-9c-1 0-2.5-1-2.5-3z" fill="#fff" />
      <text x="15" y="31" textAnchor="middle" fontSize="8" fontWeight="700" fill="#1e88e5" fontFamily="sans-serif">S</text>
      <path d="M26 18c0-4 3-8 7-8s7 4 7 8z" fill="#cfd8dc" />
      <circle cx="31" cy="14" r="1" fill="#37474f" />
      <circle cx="35" cy="14" r="1" fill="#37474f" />
      <circle cx="33" cy="12" r="1" fill="#37474f" />
      <rect x="25" y="17" width="16" height="3" rx="1" fill="#90a4ae" />
      <path d="M26 20h14l1 20c0 2-2 4-4 4h-8c-2 0-4-2-4-4z" fill="#5d4037" stroke="#3e2723" strokeWidth="1.5" />
      <text x="33" y="31" textAnchor="middle" fontSize="8" fontWeight="700" fill="#fff" fontFamily="sans-serif">P</text>
      <path d="M28 23v12" stroke="#8d6e63" strokeWidth="1.5" strokeLinecap="round" />
    </>
  ),
  oleje: (
    <>
      <rect x="11" y="3" width="8" height="5" rx="1.5" fill="#2e7d32" />
      <path d="M12 8h6v6c5 2 8 6 8 11v16c0 2-2 4-4 4H8c-2 0-4-2-4-4V25c0-5 3-9 8-11z" fill="#fbc02d" opacity=".9" />
      <path d="M12 8h6v6c5 2 8 6 8 11v3H4v-3c0-5 3-9 8-11z" fill="#fff59d" opacity=".7" />
      <rect x="7" y="28" width="16" height="10" rx="2" fill="#43a047" />
      <ellipse cx="15" cy="33" rx="3.5" ry="2.5" fill="#c0ca33" />
      <path d="M8 22c1-3 2-4 4-5" stroke="#fffde7" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M34 10h4l-1-4h-2z" fill="#c62828" />
      <rect x="33" y="10" width="6" height="4" rx="1" fill="#e53935" />
      <path d="M33 14h6v3c4 2 6 5 6 9v15c0 2-1 3-3 3H30c-2 0-3-1-3-3V26c0-4 2-7 6-9z" fill="#4e342e" />
      <rect x="29" y="28" width="14" height="9" rx="1.5" fill="#fff8e1" />
      <path d="M32 32.5h8" stroke="#c62828" strokeWidth="2" strokeLinecap="round" />
      <path d="M30 24c0-2 1-4 3-5" stroke="#8d6e63" strokeWidth="1.5" fill="none" strokeLinecap="round" />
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
      <path d="M36 6c-6 0-10 9-10 16s4 11 10 11 10-4 10-11-4-16-10-16z" fill="#fff8e1" stroke="#d7ccc8" strokeWidth="1.5" />
      <path d="M31 14c1-2 2-3 3-4" stroke="#fff" strokeWidth="2" fill="none" strokeLinecap="round" />
      <path d="M3 31L25 18l10 13z" fill="#ffe082" />
      <path d="M3 31h32v12H3z" fill="#ffca28" />
      <path d="M3 31h32" stroke="#f9a825" strokeWidth="1" />
      <circle cx="10" cy="37" r="2.5" fill="#f9a825" />
      <circle cx="21" cy="39" r="2" fill="#f9a825" />
      <circle cx="28" cy="35" r="1.5" fill="#f9a825" />
      <ellipse cx="22" cy="26" rx="2.5" ry="1.3" fill="#ffca28" />
      <ellipse cx="15" cy="29" rx="1.8" ry="1" fill="#ffca28" />
    </>
  ),
  mieso: (
    <>
      <path d="M21 27L9 39" stroke="#bdbdbd" strokeWidth="7" strokeLinecap="round" />
      <circle cx="6" cy="38" r="4" fill="#fafafa" stroke="#bdbdbd" strokeWidth="1.5" />
      <circle cx="10" cy="42" r="4" fill="#fafafa" stroke="#bdbdbd" strokeWidth="1.5" />
      <path d="M21 27L9 39" stroke="#fafafa" strokeWidth="4.5" strokeLinecap="round" />
      <path d="M41 7c-6-5-18-2-23 6-4 6-4 13 0 16s10 4 16 0c8-5 12-17 7-22z" fill="#d9822b" />
      <path d="M38 10c-4-3-12-1-15 4" stroke="#f4b866" strokeWidth="3" fill="none" strokeLinecap="round" />
      <circle cx="31" cy="20" r="1.3" fill="#a85d1a" />
      <circle cx="25" cy="24" r="1.1" fill="#a85d1a" />
      <circle cx="35" cy="15" r="1" fill="#a85d1a" />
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
