/** Porównania tekstu bez względu na wielkość liter (z polskimi znakami). */
export const normalize = (text) => text.trim().toLocaleLowerCase("pl");

/** Czy `text` zawiera wyszukiwaną frazę (pusta fraza pasuje zawsze). */
export const includesText = (text, query) => !normalize(query) || normalize(text).includes(normalize(query));
