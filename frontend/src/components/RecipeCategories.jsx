import { useEffect, useState } from "react";
import { api } from "../api.js";

/** Jedna kategoria: emoji i nazwa do edycji, zapis przyciskiem, usuwanie pustej kategorii. */
function CategoryRow({ category, onChanged, onError }) {
  const [emoji, setEmoji] = useState(category.emoji);
  const [label, setLabel] = useState(category.label);
  const [busy, setBusy] = useState(false);

  const changes = {};
  if (emoji.trim() !== category.emoji) changes.emoji = emoji.trim();
  if (label.trim() !== category.label) changes.label = label.trim();
  const dirty = Object.keys(changes).length > 0;

  async function run(action) {
    setBusy(true);
    onError(null);
    try {
      await action();
      await onChanged();
    } catch (err) {
      onError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function save(e) {
    e.preventDefault();
    if (dirty && emoji.trim() && label.trim()) run(() => api.patch(`/recipe-categories/${category.key}`, changes));
  }

  function remove() {
    if (window.confirm(`Usunąć kategorię „${category.label}”?`)) run(() => api.del(`/recipe-categories/${category.key}`));
  }

  return (
    <form className="recipe-category-row" onSubmit={save}>
      <input
        className="input emoji-input"
        value={emoji}
        onChange={(e) => setEmoji(e.target.value)}
        maxLength={16}
        aria-label="Emoji"
      />
      <input className="input" value={label} onChange={(e) => setLabel(e.target.value)} maxLength={80} aria-label="Nazwa" />
      <span className="muted recipe-category-count">{category.recipes} przep.</span>
      <button className="btn small" disabled={busy || !dirty || !emoji.trim() || !label.trim()}>
        Zapisz
      </button>
      <button
        type="button"
        className="btn small danger"
        onClick={remove}
        disabled={busy || category.recipes > 0}
        title={category.recipes > 0 ? "Najpierw przenieś przepisy do innej kategorii" : "Usuń kategorię"}
      >
        Usuń
      </button>
    </form>
  );
}

/** Okno zarządzania kategoriami przepisów: edycja nazwy i emoji, dodawanie, usuwanie pustych. */
export default function RecipeCategories({ categories, onChanged, onClose }) {
  const [emoji, setEmoji] = useState("");
  const [label, setLabel] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function add(e) {
    e.preventDefault();
    if (!emoji.trim() || !label.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api.post("/recipe-categories", { emoji: emoji.trim(), label: label.trim() });
      setEmoji("");
      setLabel("");
      await onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal card" role="dialog" aria-label="Kategorie przepisów">
        <div className="admin-head">
          <h3>Kategorie przepisów</h3>
          <button className="icon-btn" onClick={onClose} aria-label="Zamknij">
            ✕
          </button>
        </div>

        {error && <div className="error">{error}</div>}

        <div className="recipe-category-list">
          {categories.map((c) => (
            // key z nazwą i emoji: po zapisie wiersz startuje od nowych wartości z serwera.
            <CategoryRow key={`${c.key}-${c.label}-${c.emoji}`} category={c} onChanged={onChanged} onError={setError} />
          ))}
        </div>

        <form className="recipe-category-row recipe-category-add" onSubmit={add}>
          <input
            className="input emoji-input"
            value={emoji}
            onChange={(e) => setEmoji(e.target.value)}
            placeholder="🙂"
            maxLength={16}
            aria-label="Emoji nowej kategorii"
          />
          <input
            className="input"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="Nowa kategoria"
            maxLength={80}
            aria-label="Nazwa nowej kategorii"
          />
          <button className="btn primary" disabled={busy || !emoji.trim() || !label.trim()}>
            Dodaj
          </button>
        </form>
        <p className="muted">Emoji pokazuje się na kafelku przepisu, który nie ma zdjęcia.</p>
      </div>
    </div>
  );
}
