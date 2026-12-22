import { normalize } from "../../lib/text.js";

const MAX_SUGGESTIONS = 6;

/**
 * Podpowiedzi produktów do wpisanego tekstu: zawierające go, bez tych, które już są na liście.
 * Najpierw zaczynające się od tekstu; w grupie kolejność z serwera (najczęściej używane).
 */
export function suggestProducts(products, query, onList) {
  const q = normalize(query);
  if (!q) return [];
  return products
    .filter((p) => {
      const key = normalize(p.name);
      return key !== q && key.includes(q) && !onList.has(key);
    })
    .sort((a, b) => normalize(b.name).startsWith(q) - normalize(a.name).startsWith(q))
    .slice(0, MAX_SUGGESTIONS);
}

/** Pozycje do kupienia ułożone wg kolejności kategorii. */
export function sortByCategory(items, categories) {
  return categories.flatMap((c) => items.filter((i) => i.category === c.key));
}

/** Przesuwa element `fromKey` na miejsce `toKey` (przeciąganie kafelków). */
export function moveItem(list, fromKey, toKey) {
  const from = list.findIndex((c) => c.key === fromKey);
  const to = list.findIndex((c) => c.key === toKey);
  const next = [...list];
  next.splice(to, 0, ...next.splice(from, 1));
  return next;
}
