import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import CategoryIcon from "../icons/CategoryIcon.jsx";

export default function Shopping() {
  const { data: categories } = usePolling("/categories");
  const { data: items, error, reload } = usePolling("/shopping");
  const [name, setName] = useState("");
  const [category, setCategory] = useState("inne");
  const [saving, setSaving] = useState(false);

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    try {
      await api.post("/shopping", { name: name.trim(), category });
      setName("");
      await reload();
    } finally {
      setSaving(false);
    }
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
  const groups = (categories ?? [])
    .map((c) => ({ ...c, items: toBuy.filter((i) => i.category === c.key) }))
    .filter((g) => g.items.length);

  return (
    <section className="shopping">
      <form className="card add-form" onSubmit={add}>
        <div className="add-row">
          <input
            className="input"
            placeholder="Co kupić?"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={200}
          />
          <button className="btn primary" disabled={saving || !name.trim()}>
            Dodaj
          </button>
        </div>
        <div className="category-grid" role="radiogroup" aria-label="Kategoria">
          {(categories ?? []).map((c) => (
            <button
              type="button"
              key={c.key}
              role="radio"
              aria-checked={category === c.key}
              className={`category-chip ${category === c.key ? "selected" : ""}`}
              onClick={() => setCategory(c.key)}
            >
              <CategoryIcon category={c.key} size={36} />
              <span>{c.label}</span>
            </button>
          ))}
        </div>
      </form>

      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}

      {items && !toBuy.length && <p className="empty">Lista zakupów jest pusta 🎉</p>}

      {groups.map((g) => (
        <div key={g.key} className="card group">
          <h3 className="group-title">
            <CategoryIcon category={g.key} size={28} />
            {g.label}
            <span className="count">{g.items.length}</span>
          </h3>
          <ul className="list">
            {g.items.map((item) => (
              <li key={item.id} className="list-item">
                <button className="item-main" onClick={() => toggle(item)}>
                  <span className="checkbox" />
                  <CategoryIcon category={item.category} size={28} />
                  <span className="item-name">{item.name}</span>
                </button>
                <button className="icon-btn" onClick={() => remove(item)} aria-label="Usuń">
                  ✕
                </button>
              </li>
            ))}
          </ul>
        </div>
      ))}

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
                  <CategoryIcon category={item.category} size={28} />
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
