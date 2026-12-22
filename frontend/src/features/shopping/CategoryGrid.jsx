import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import CategoryIcon from "./CategoryIcon.jsx";
import { moveItem } from "./shopping.js";

/**
 * Kafelki kategorii: wybór kategorii nowego produktu, a w trybie „Ułóż kategorie”
 * przeciąganie palcem / myszą (kolejność zapisuje się na serwerze dla wszystkich).
 */
export default function CategoryGrid({ categories, value, onChange }) {
  const [arranging, setArranging] = useState(false);
  const [dragKey, setDragKey] = useState(null);
  // Kolejność w trakcie przeciągania i zapisu; null = kolejność z serwera.
  const [localOrder, setLocalOrder] = useState(null);
  const shown = localOrder ?? categories;
  const reorder = useApiMutation((keys) => api.put("/categories/order", { keys }));

  function startDrag(e, key) {
    e.preventDefault();
    e.currentTarget.releasePointerCapture?.(e.pointerId);
    setLocalOrder(categories);
    setDragKey(key);
  }

  function moveDrag(e) {
    if (!dragKey) return;
    const overKey = document.elementFromPoint(e.clientX, e.clientY)?.closest("[data-key]")?.dataset.key;
    if (overKey && overKey !== dragKey) setLocalOrder((list) => moveItem(list, dragKey, overKey));
  }

  async function endDrag() {
    if (!dragKey) return;
    setDragKey(null);
    const changed = localOrder.some((c, i) => c.key !== categories[i]?.key);
    try {
      if (changed) await reorder.mutateAsync(localOrder.map((c) => c.key));
    } finally {
      setLocalOrder(null);
    }
  }

  return (
    <>
      <div
        className={`category-grid ${arranging ? "arranging" : ""}`}
        role={arranging ? "list" : "radiogroup"}
        aria-label="Kategoria"
        onPointerMove={moveDrag}
        onPointerUp={endDrag}
        onPointerCancel={endDrag}
        onPointerLeave={endDrag}
      >
        {shown.map((c) =>
          arranging ? (
            <div
              key={c.key}
              data-key={c.key}
              role="listitem"
              className={`category-chip ${dragKey === c.key ? "dragging" : ""}`}
              onPointerDown={(e) => startDrag(e, c.key)}
            >
              <CategoryIcon category={c.key} categories={shown} size={36} />
              <span>{c.label}</span>
            </div>
          ) : (
            <button
              type="button"
              key={c.key}
              role="radio"
              aria-checked={value === c.key}
              className={`category-chip ${value === c.key ? "selected" : ""}`}
              onClick={() => onChange(c.key)}
            >
              <CategoryIcon category={c.key} categories={shown} size={36} />
              <span>{c.label}</span>
            </button>
          ),
        )}
      </div>
      <div className="arrange-row">
        {arranging && <span className="muted">Przeciągnij kafelki, aby zmienić kolejność</span>}
        <button type="button" className="btn small" onClick={() => setArranging((a) => !a)}>
          {arranging ? "Gotowe" : "Ułóż kategorie"}
        </button>
      </div>
    </>
  );
}
