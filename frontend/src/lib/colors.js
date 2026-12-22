/** Ciemny lub biały tekst — zależnie od jasności tła (np. żółty „Razem” potrzebuje ciemnego). */
export function textColor(hex) {
  const n = parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  return 0.299 * r + 0.587 * g + 0.114 * b > 160 ? "#1d2b22" : "#fff";
}
