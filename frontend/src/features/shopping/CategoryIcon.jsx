import { defaultItem } from "../../lib/defaults.js";

/** Ikona kategorii zakupów: plik wskazany polem `icon` w shopping_categories.json. */
export default function CategoryIcon({ category, categories, size = 32 }) {
  const list = categories ?? [];
  const icon = (list.find((c) => c.key === category) ?? defaultItem(list))?.icon;
  return icon ? (
    <img src={`/api/icons/${icon}`} width={size} height={size} alt="" className="category-icon" />
  ) : (
    <span style={{ width: size, height: size }} className="category-icon" />
  );
}
