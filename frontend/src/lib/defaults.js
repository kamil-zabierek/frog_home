/** Pozycja słownika oznaczona w JSON jako "default": true (albo pierwsza, gdy żadnej nie oznaczono). */
export function defaultItem(items) {
  return items.find((i) => i.default) ?? items[0];
}

export const defaultKey = (items) => defaultItem(items ?? [])?.key ?? null;
