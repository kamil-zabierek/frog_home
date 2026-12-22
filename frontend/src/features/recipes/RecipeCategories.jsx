import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Modal from "../../components/Modal.jsx";

/** Jedna kategoria: emoji i nazwa do edycji, zapis przyciskiem, usuwanie pustej kategorii. */
function CategoryRow({ category, onError }) {
  const [emoji, setEmoji] = useState(category.emoji);
  const [label, setLabel] = useState(category.label);
  const options = { inlineError: true, onError };
  const save = useApiMutation((changes) => api.patch(`/recipe-categories/${category.key}`, changes), options);
  const remove = useApiMutation(() => api.del(`/recipe-categories/${category.key}`), options);
  const busy = save.isPending || remove.isPending;

  const changes = {};
  if (emoji.trim() !== category.emoji) changes.emoji = emoji.trim();
  if (label.trim() !== category.label) changes.label = label.trim();
  const valid = Object.keys(changes).length > 0 && emoji.trim() && label.trim();

  function submit(e) {
    e.preventDefault();
    if (valid) save.mutate(changes);
  }

  function confirmRemove() {
    if (window.confirm(`Usunąć kategorię „${category.label}”?`)) remove.mutate();
  }

  return (
    <form className="recipe-category-row" onSubmit={submit}>
      <input
        className="input emoji-input"
        value={emoji}
        onChange={(e) => setEmoji(e.target.value)}
        maxLength={16}
        aria-label="Emoji"
      />
      <input
        className="input"
        value={label}
        onChange={(e) => setLabel(e.target.value)}
        maxLength={80}
        aria-label="Nazwa"
      />
      <span className="muted recipe-category-count">{category.recipes} przep.</span>
      <button className="btn small" disabled={busy || !valid}>
        Zapisz
      </button>
      <button
        type="button"
        className="btn small danger"
        onClick={confirmRemove}
        disabled={busy || category.recipes > 0}
        title={category.recipes > 0 ? "Najpierw przenieś przepisy do innej kategorii" : "Usuń kategorię"}
      >
        Usuń
      </button>
    </form>
  );
}

/** Okno zarządzania kategoriami przepisów: edycja nazwy i emoji, dodawanie, usuwanie pustych. */
export default function RecipeCategories({ categories, onClose }) {
  const [emoji, setEmoji] = useState("");
  const [label, setLabel] = useState("");
  const [error, setError] = useState(null);
  const add = useApiMutation(() => api.post("/recipe-categories", { emoji: emoji.trim(), label: label.trim() }), {
    inlineError: true,
    onMutate: () => setError(null),
    onSuccess: () => {
      setEmoji("");
      setLabel("");
    },
    onError: setError,
  });

  function submit(e) {
    e.preventDefault();
    if (emoji.trim() && label.trim()) add.mutate();
  }

  return (
    <Modal title="Kategorie przepisów" onClose={onClose} closeButton>
      <ErrorMessage error={error} />
      <div className="recipe-category-list">
        {categories.map((c) => (
          // key z nazwą i emoji: po zapisie wiersz startuje od nowych wartości z serwera.
          <CategoryRow key={`${c.key}-${c.label}-${c.emoji}`} category={c} onError={setError} />
        ))}
      </div>

      <form className="recipe-category-row recipe-category-add" onSubmit={submit}>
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
        <button className="btn primary" disabled={add.isPending || !emoji.trim() || !label.trim()}>
          Dodaj
        </button>
      </form>
      <p className="muted">Emoji pokazuje się na kafelku przepisu, który nie ma zdjęcia.</p>
    </Modal>
  );
}
