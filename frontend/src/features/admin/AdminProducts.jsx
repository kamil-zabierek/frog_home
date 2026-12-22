import { useState } from "react";
import { api } from "../../api/client.js";
import { useAdminProducts, useApiMutation, useShoppingCategories } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import { defaultKey } from "../../lib/defaults.js";
import { includesText } from "../../lib/text.js";
import CategoryIcon from "../shopping/CategoryIcon.jsx";
import Notice from "./Notice.jsx";
import { useNotice } from "./useNotice.js";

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
  const { data: products, error } = useAdminProducts();
  const { data: categories = [] } = useShoppingCategories();
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("");
  const [editing, setEditing] = useState(null);
  const [newName, setNewName] = useState("");
  // null = domyślna kategoria (z JSON).
  const [pickedNewCategory, setNewCategory] = useState(null);
  const newCategory = pickedNewCategory ?? defaultKey(categories);
  const notice = useNotice();
  const action = { inlineError: true, onError: notice.error };

  const add = useApiMutation((body) => api.post("/admin/products", body), {
    ...action,
    onSuccess: (p) => {
      setNewName("");
      notice.info(`Dodano „${p.name}”.`);
    },
  });
  const save = useApiMutation(({ id, changes }) => api.patch(`/admin/products/${id}`, changes), {
    ...action,
    onSuccess: (p) => {
      setEditing(null);
      notice.info(`Zapisano „${p.name}”.`);
    },
  });
  const remove = useApiMutation((p) => api.del(`/admin/products/${p.id}`), {
    ...action,
    onSuccess: (_, p) => notice.info(`Usunięto „${p.name}”.`),
  });

  function submitNew(e) {
    e.preventDefault();
    add.mutate({ name: newName.trim(), category: newCategory });
  }

  function confirmRemove(product) {
    if (window.confirm(`Usunąć „${product.name}” z bazy produktów?`)) remove.mutate(product);
  }

  const labels = Object.fromEntries(categories.map((c) => [c.key, c.label]));
  const visible = (products ?? [])
    .filter((p) => (!filter || p.category === filter) && includesText(p.name, query))
    .sort(byName);

  return (
    <div className="admin-products">
      <ErrorMessage error={error} />
      <Notice notice={notice.notice} />

      <form className="admin-add product-add" onSubmit={submitNew}>
        <h4>Dodaj produkt</h4>
        <div className="field-row">
          <input
            className="input"
            placeholder="Nazwa produktu"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            maxLength={200}
          />
          <CategorySelect categories={categories} value={newCategory ?? ""} onChange={setNewCategory} />
          <button className="btn primary" disabled={add.isPending || !newName.trim()}>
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
                onSave={(changes) => save.mutate({ id: p.id, changes })}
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
                  <button className="btn small danger" onClick={() => confirmRemove(p)}>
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
