import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import CategoryIcon from "./CategoryIcon.jsx";
import { defaultKey } from "../defaults.js";

export default function Shopping() {
  const { data: serverCategories, reload: reloadCategories } = usePolling("/categories");
  const { data: items, error, reload } = usePolling("/shopping");
  const { data: products, reload: reloadProducts } = usePolling("/products");
  const [name, setName] = useState("");
  // null = domyślna kategoria (z JSON), dopóki użytkownik nie wybierze innej.
  const [pickedCategory, setCategory] = useState(null);
  const [saving, setSaving] = useState(false);
  // Podpowiedzi zapamiętanych produktów pod polem nazwy.
  const [suggestOpen, setSuggestOpen] = useState(false);
  const [activeSuggestion, setActiveSuggestion] = useState(-1);
  const [addError, setAddError] = useState(null);
  // Tryb układania kategorii: kafelki przeciąga się palcem / myszą zamiast je wybierać.
  const [arranging, setArranging] = useState(false);
  const [dragKey, setDragKey] = useState(null);
  // Kolejność w trakcie przeciągania i zapisu; null = kolejność z serwera.
  const [localOrder, setLocalOrder] = useState(null);
  const categories = localOrder ?? serverCategories;
  const category = pickedCategory ?? defaultKey(categories);

  function startDrag(e, key) {
    e.preventDefault();
    e.currentTarget.releasePointerCapture?.(e.pointerId);
    setLocalOrder(categories);
    setDragKey(key);
  }

  function moveDrag(e) {
    if (!dragKey) return;
    const target = document.elementFromPoint(e.clientX, e.clientY)?.closest("[data-key]");
    const overKey = target?.dataset.key;
    if (!overKey || overKey === dragKey) return;
    setLocalOrder((list) => {
      const from = list.findIndex((c) => c.key === dragKey);
      const to = list.findIndex((c) => c.key === overKey);
      const next = [...list];
      next.splice(to, 0, ...next.splice(from, 1));
      return next;
    });
  }

  async function endDrag() {
    if (!dragKey) return;
    setDragKey(null);
    const changed = localOrder.some((c, i) => c.key !== serverCategories[i]?.key);
    try {
      if (changed) await api.put("/categories/order", { keys: localOrder.map((c) => c.key) });
      await reloadCategories();
    } finally {
      setLocalOrder(null);
    }
  }

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    if (alreadyOnList) return;
    setSaving(true);
    setAddError(null);
    try {
      await api.post("/shopping", { name: name.trim(), category });
      setName("");
      setSuggestOpen(false);
      await Promise.all([reload(), reloadProducts()]);
    } catch (err) {
      // Np. 409 — ktoś w międzyczasie dodał ten sam produkt na innym urządzeniu.
      setAddError(err.message);
      reload();
    } finally {
      setSaving(false);
    }
  }

  const query = name.trim().toLowerCase();
  // Produkty, które już są do kupienia — nie można ich dodać drugi raz.
  const onList = new Set(
    (items ?? []).filter((i) => !i.bought).map((i) => i.name.trim().toLowerCase())
  );
  const alreadyOnList = query !== "" && onList.has(query);
  const suggestions =
    suggestOpen && query
      ? (products ?? [])
          .filter((p) => {
            const key = p.name.toLowerCase();
            return key !== query && key.includes(query) && !onList.has(key);
          })
          // Najpierw te, które zaczynają się od wpisanego tekstu; w grupie kolejność z serwera (najczęstsze).
          .sort((a, b) => b.name.toLowerCase().startsWith(query) - a.name.toLowerCase().startsWith(query))
          .slice(0, 6)
      : [];

  function changeName(value) {
    setName(value);
    setAddError(null);
    setSuggestOpen(true);
    setActiveSuggestion(-1);
    // Wpisana pełna nazwa znanego produktu — od razu jego kategoria.
    const exact = (products ?? []).find((p) => p.name.toLowerCase() === value.trim().toLowerCase());
    if (exact) setCategory(exact.category);
  }

  function pickSuggestion(product) {
    setName(product.name);
    setCategory(product.category);
    setSuggestOpen(false);
    setActiveSuggestion(-1);
  }

  function suggestionKeys(e) {
    if (!suggestions.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      // Cykl po -1 (samo pole) … ostatnia podpowiedź.
      const step = e.key === "ArrowDown" ? 1 : -1;
      const n = suggestions.length + 1;
      setActiveSuggestion((i) => ((i + 1 + step + n) % n) - 1);
    } else if (e.key === "Enter" && activeSuggestion >= 0 && activeSuggestion < suggestions.length) {
      e.preventDefault();
      pickSuggestion(suggestions[activeSuggestion]);
    } else if (e.key === "Tab" && !e.shiftKey) {
      e.preventDefault();
      pickSuggestion(suggestions[Math.max(activeSuggestion, 0)]);
    } else if (e.key === "Escape") {
      setSuggestOpen(false);
    }
  }

  async function forgetProduct(product) {
    await api.del(`/products/${product.id}`);
    reloadProducts();
  }

  async function toggle(item) {
    await api.patch(`/shopping/${item.id}`, { bought: !item.bought });
    reload();
  }

  async function remove(item) {
    await api.del(`/shopping/${item.id}`);
    reload();
  }

  async function clearBought() {
    if (!window.confirm("Usunąć wszystkie kupione produkty z listy?")) return;
    await api.del("/shopping/bought");
    reload();
  }

  const labels = Object.fromEntries((categories ?? []).map((c) => [c.key, c.label]));
  const toBuy = (items ?? []).filter((i) => !i.bought);
  const bought = (items ?? []).filter((i) => i.bought);
  const sortedToBuy = (categories ?? []).flatMap((c) =>
    toBuy.filter((i) => i.category === c.key)
  );

  return (
    <section className="shopping">
      <form className="card add-form" onSubmit={add}>
        <div className="add-row">
          <div className="suggest-wrap">
            <input
              className="input"
              placeholder="Co kupić?"
              value={name}
              onChange={(e) => changeName(e.target.value)}
              onKeyDown={suggestionKeys}
              onBlur={() => setSuggestOpen(false)}
              maxLength={200}
              autoComplete="off"
              role="combobox"
              aria-expanded={suggestions.length > 0}
              aria-controls="product-suggestions"
            />
            {suggestions.length > 0 && (
              <ul className="suggestions" id="product-suggestions" role="listbox">
                {suggestions.map((p, i) => (
                  <li
                    key={p.id}
                    role="option"
                    aria-selected={i === activeSuggestion}
                    className={`suggestion ${i === activeSuggestion ? "active" : ""}`}
                    // mousedown zamiast click: nie zabiera fokusu z pola (blur zamknąłby listę).
                    onMouseDown={(e) => {
                      e.preventDefault();
                      pickSuggestion(p);
                    }}
                  >
                    <CategoryIcon category={p.category} categories={categories} size={24} />
                    <span className="item-name">{p.name}</span>
                    <button
                      type="button"
                      className="icon-btn small"
                      aria-label={`Zapomnij „${p.name}”`}
                      title="Zapomnij ten produkt"
                      onMouseDown={(e) => {
                        e.preventDefault();
                        e.stopPropagation();
                        forgetProduct(p);
                      }}
                    >
                      ✕
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <button className="btn primary" disabled={saving || !name.trim() || alreadyOnList}>
            Dodaj
          </button>
        </div>
        {(alreadyOnList || addError) && (
          <p className="add-hint" role="status">
            {alreadyOnList ? `„${name.trim()}” już jest na liście` : addError}
          </p>
        )}
        <div
          className={`category-grid ${arranging ? "arranging" : ""}`}
          role={arranging ? "list" : "radiogroup"}
          aria-label="Kategoria"
          onPointerMove={moveDrag}
          onPointerUp={endDrag}
          onPointerCancel={endDrag}
          onPointerLeave={endDrag}
        >
          {(categories ?? []).map((c) =>
            arranging ? (
              <div
                key={c.key}
                data-key={c.key}
                role="listitem"
                className={`category-chip ${dragKey === c.key ? "dragging" : ""}`}
                onPointerDown={(e) => startDrag(e, c.key)}
              >
                <CategoryIcon category={c.key} categories={categories} size={36} />
                <span>{c.label}</span>
              </div>
            ) : (
              <button
                type="button"
                key={c.key}
                role="radio"
                aria-checked={category === c.key}
                className={`category-chip ${category === c.key ? "selected" : ""}`}
                onClick={() => setCategory(c.key)}
              >
                <CategoryIcon category={c.key} categories={categories} size={36} />
                <span>{c.label}</span>
              </button>
            )
          )}
        </div>
        <div className="arrange-row">
          {arranging && <span className="muted">Przeciągnij kafelki, aby zmienić kolejność</span>}
          <button type="button" className="btn small" onClick={() => setArranging((a) => !a)}>
            {arranging ? "Gotowe" : "Ułóż kategorie"}
          </button>
        </div>
      </form>

      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}

      {items && !toBuy.length && <p className="empty">Lista zakupów jest pusta 🎉</p>}

      {sortedToBuy.length > 0 && (
        <div className="card group">
          <ul className="list">
            {sortedToBuy.map((item) => (
              <li key={item.id} className="list-item">
                <button className="item-main" onClick={() => toggle(item)}>
                  <span className="checkbox" />
                  <CategoryIcon category={item.category} categories={categories} size={28} />
                  <span className="item-name">{item.name}</span>
                </button>
                <button className="icon-btn" onClick={() => remove(item)} aria-label="Usuń">
                  ✕
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {bought.length > 0 && (
        <div className="card group bought">
          <h3 className="group-title">
            W koszyku
            <span className="count">{bought.length}</span>
            <button className="btn small" onClick={clearBought}>
              Usuń kupione
            </button>
          </h3>
          <ul className="list">
            {bought.map((item) => (
              <li key={item.id} className="list-item done">
                <button className="item-main" onClick={() => toggle(item)}>
                  <span className="checkbox checked">✓</span>
                  <CategoryIcon category={item.category} categories={categories} size={28} />
                  <span className="item-name">{item.name}</span>
                  <span className="muted">{labels[item.category]}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
