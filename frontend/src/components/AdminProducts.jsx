import { useEffect, useState } from "react";
import { api } from "../api.js";
import CategoryIcon from "./CategoryIcon.jsx";
import { defaultKey } from "../defaults.js";

const byName = (a, b) => a.name.localeCompare(b.name, "pl", { sensitivity: "base" });

function CategorySelect({ categories, value, onChange, allLabel }) {
  return (
    <select className="select" value={value} onChange={(e) => onChange(e.target.value)}>
      {allLabel && <option value="">{allLabel}</option>}
      {categories.map((c) => (
        <option key={c.key} value={c.key}>
          {c.label}
        </option>
      ))}
    </select>
  );
}

/** Edycja jednego produktu w miejscu wiersza listy. */
function EditProduct({ product, categories, onSave, onCancel }) {
  const [name, setName] = useState(product.name);
  const [category, setCategory] = useState(product.category);

  function submit(e) {
    e.preventDefault();
    onSave({ name: name.trim(), category });
  }

  return (
    <form className="product-edit" onSubmit={submit}>
      <input className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} autoFocus />
      <CategorySelect categories={categories} value={category} onChange={setCategory} />
      <div className="admin-actions">
        <button type="button" className="btn small" onClick={onCancel}>
          Anuluj
        </button>
        <button className="btn small primary" disabled={!name.trim()}>
          Zapisz
        </button>
      </div>
    </form>
  );
}

/** Baza produktów (podpowiedzi przy dodawaniu zakupów) — przeglądanie, dodawanie, edycja, usuwanie. */
export default function AdminProducts() {
  const [products, setProducts] = useState(null);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");
  const [editing, setEditing] = useState(null);
  const [newName, setNewName] = useState("");
  // null = domyślna kategoria (z JSON).
  const [pickedNewCategory, setNewCategory] = useState(null);

  async function load() {
    try {
      setProducts(await api.get("/admin/products"));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
    api.get("/categories").then(setCategories, (err) => setError(err.message));
  }, []);

  async function run(action, message) {
    setError(null);
    setInfo(null);
    try {
      await action();
      if (message) setInfo(message);
      await load();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    }
  }

  function add(e) {
    e.preventDefault();
    const name = newName.trim();
    run(() => api.post("/admin/products", { name, category: newCategory }), `Dodano „${name}”.`).then(
      (ok) => ok && setNewName("")
    );
  }

  async function save(product, changes) {
    const ok = await run(() => api.patch(`/admin/products/${product.id}`, changes), `Zapisano „${changes.name}”.`);
    if (ok) setEditing(null);
  }

  function remove(product) {
    if (!window.confirm(`Usunąć „${product.name}” z bazy produktów?`)) return;
    run(() => api.del(`/admin/products/${product.id}`), `Usunięto „${product.name}”.`);
  }

  const labels = Object.fromEntries(categories.map((c) => [c.key, c.label]));
  const newCategory = pickedNewCategory ?? defaultKey(categories);
  const q = query.trim().toLocaleLowerCase("pl");
  const visible = (products ?? [])
    .filter((p) => (!filter || p.category === filter) && (!q || p.name.toLocaleLowerCase("pl").includes(q)))
    .sort(byName);

  return (
    <div className="admin-products">
      {error && <div className="error">{error}</div>}
      {info && <div className="info">{info}</div>}

      <form className="admin-add product-add" onSubmit={add}>
        <h4>Dodaj produkt</h4>
        <div className="field-row">
          <input
            className="input"
            placeholder="Nazwa produktu"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            maxLength={200}
          />
          <CategorySelect categories={categories} value={newCategory} onChange={setNewCategory} />
          <button className="btn primary" disabled={!newName.trim()}>
            Dodaj
          </button>
        </div>
      </form>

      <div className="field-row product-filters">
        <input
          className="input"
          type="search"
          placeholder="Szukaj produktu…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <CategorySelect categories={categories} value={filter} onChange={setFilter} allLabel="Wszystkie kategorie" />
      </div>
      {products && (
        <div className="muted">
          {visible.length === products.length
            ? `${products.length} produktów w bazie`
            : `Pokazano ${visible.length} z ${products.length}`}
        </div>
      )}

      <ul className="list product-list">
        {visible.map((p) => (
          <li key={p.id} className="product-row">
            {editing === p.id ? (
              <EditProduct
                product={p}
                categories={categories}
                onCancel={() => setEditing(null)}
                onSave={(changes) => save(p, changes)}
              />
            ) : (
              <>
                <CategoryIcon category={p.category} categories={categories} size={28} />
                <span className="product-name">
                  {p.name}
                  <span className="muted">
                    {" "}
                    · {labels[p.category] ?? p.category}
                    {p.uses > 0 && ` · użyto ${p.uses}×`}
                  </span>
                </span>
                <span className="admin-buttons">
                  <button className="btn small" onClick={() => setEditing(p.id)}>
                    Edytuj
                  </button>
                  <button className="btn small danger" onClick={() => remove(p)}>
                    Usuń
                  </button>
                </span>
              </>
            )}
          </li>
        ))}
      </ul>
      {products && !visible.length && <p className="empty">Brak produktów pasujących do wyszukiwania.</p>}
    </div>
  );
}
