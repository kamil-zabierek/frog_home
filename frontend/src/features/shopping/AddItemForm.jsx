import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation, useProducts } from "../../api/queries.js";
import { defaultKey } from "../../lib/defaults.js";
import { normalize } from "../../lib/text.js";
import CategoryGrid from "./CategoryGrid.jsx";
import CategoryIcon from "./CategoryIcon.jsx";
import { suggestProducts } from "./shopping.js";

/** Dodawanie produktu: nazwa z podpowiedziami zapamiętanych produktów i kafelki kategorii. */
export default function AddItemForm({ categories, onList }) {
  const { data: products = [] } = useProducts();
  const [name, setName] = useState("");
  // null = domyślna kategoria (z JSON), dopóki użytkownik nie wybierze innej.
  const [pickedCategory, setCategory] = useState(null);
  const category = pickedCategory ?? defaultKey(categories);
  const [suggestOpen, setSuggestOpen] = useState(false);
  const [active, setActive] = useState(-1);

  const add = useApiMutation((body) => api.post("/shopping", body), {
    // Np. 409 — ktoś w międzyczasie dodał ten sam produkt na innym urządzeniu.
    inlineError: true,
    onSuccess: () => {
      setName("");
      setSuggestOpen(false);
    },
  });
  const forget = useApiMutation((product) => api.del(`/products/${product.id}`));

  const alreadyOnList = normalize(name) !== "" && onList.has(normalize(name));
  const suggestions = suggestOpen ? suggestProducts(products, name, onList) : [];

  function submit(e) {
    e.preventDefault();
    if (name.trim() && !alreadyOnList) add.mutate({ name: name.trim(), category });
  }

  function changeName(value) {
    setName(value);
    add.reset();
    setSuggestOpen(true);
    setActive(-1);
    // Wpisana pełna nazwa znanego produktu — od razu jego kategoria.
    const exact = products.find((p) => normalize(p.name) === normalize(value));
    if (exact) setCategory(exact.category);
  }

  function pick(product) {
    setName(product.name);
    setCategory(product.category);
    setSuggestOpen(false);
    setActive(-1);
  }

  function onKeyDown(e) {
    if (!suggestions.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      // Cykl po -1 (samo pole) … ostatnia podpowiedź.
      const step = e.key === "ArrowDown" ? 1 : -1;
      const n = suggestions.length + 1;
      setActive((i) => ((i + 1 + step + n) % n) - 1);
    } else if (e.key === "Enter" && active >= 0 && active < suggestions.length) {
      e.preventDefault();
      pick(suggestions[active]);
    } else if (e.key === "Tab" && !e.shiftKey) {
      e.preventDefault();
      pick(suggestions[Math.max(active, 0)]);
    } else if (e.key === "Escape") {
      setSuggestOpen(false);
    }
  }

  return (
    <form className="card add-form" onSubmit={submit}>
      <div className="add-row">
        <div className="suggest-wrap">
          <input
            className="input"
            placeholder="Co kupić?"
            value={name}
            onChange={(e) => changeName(e.target.value)}
            onKeyDown={onKeyDown}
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
                  aria-selected={i === active}
                  className={`suggestion ${i === active ? "active" : ""}`}
                  // mousedown zamiast click: nie zabiera fokusu z pola (blur zamknąłby listę).
                  onMouseDown={(e) => {
                    e.preventDefault();
                    pick(p);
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
                      forget.mutate(p);
                    }}
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        <button className="btn primary" disabled={add.isPending || !name.trim() || alreadyOnList}>
          Dodaj
        </button>
      </div>
      {alreadyOnList ? (
        <p className="add-hint" role="status">
          „{name.trim()}” już jest na liście
        </p>
      ) : (
        add.error && (
          <p className="add-hint" role="status">
            {add.error.message}
          </p>
        )
      )}
      <CategoryGrid categories={categories} value={category} onChange={setCategory} />
    </form>
  );
}
