import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import RecipeForm from "./RecipeForm.jsx";
import RecipeCategories from "./RecipeCategories.jsx";

const imageUrl = (r) => `/api/recipes/${r.id}/image?v=${r.image_version}`;

/** Zdjęcie przepisu, a bez zdjęcia — emoji jego kategorii. */
function RecipeImage({ recipe, category, className }) {
  return recipe.has_image ? (
    <img src={imageUrl(recipe)} alt="" className={className} loading="lazy" />
  ) : (
    <div className={`${className} recipe-placeholder`} aria-hidden="true">
      {category?.emoji}
    </div>
  );
}

/** Jeden przepis: zdjęcie, składniki (do odhaczania w trakcie gotowania) i kroki. */
function RecipeDetail({ recipe, category, onBack, onEdit, onDelete }) {
  const [done, setDone] = useState([]);
  const toggle = (i) => setDone((d) => (d.includes(i) ? d.filter((x) => x !== i) : [...d, i]));

  return (
    <article className="recipe-detail">
      <div className="recipe-detail-bar">
        <button className="btn" onClick={onBack}>
          ← Przepisy
        </button>
        <span className="spacer" />
        <button className="btn" onClick={onEdit}>
          Edytuj
        </button>
        <button className="btn danger" onClick={onDelete}>
          Usuń
        </button>
      </div>

      <div className="card recipe-detail-card">
        <RecipeImage recipe={recipe} category={category} className="recipe-detail-image" />
        <h2 className="recipe-detail-title">{recipe.title}</h2>
        <div className="muted">
          {category?.label ?? recipe.category}
          {recipe.servings && ` · ${recipe.servings}`}
        </div>

        <div className="recipe-columns">
          <section>
            <h3>Składniki</h3>
            {recipe.ingredients.length ? (
              <ul className="recipe-ingredients">
                {recipe.ingredients.map((ing, i) => (
                  <li key={i}>
                    <label className={done.includes(i) ? "done" : ""}>
                      <input type="checkbox" checked={done.includes(i)} onChange={() => toggle(i)} />
                      {ing}
                    </label>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">Brak składników.</p>
            )}
          </section>
          <section>
            <h3>Przygotowanie</h3>
            {recipe.steps.length ? (
              <ol className="recipe-steps">
                {recipe.steps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ol>
            ) : (
              <p className="muted">Brak kroków.</p>
            )}
          </section>
        </div>

        {recipe.source && (
          <p className="muted recipe-source">
            Źródło:{" "}
            {/^https?:\/\//.test(recipe.source) ? (
              <a href={recipe.source} target="_blank" rel="noreferrer">
                {recipe.source.replace(/^https?:\/\/(www\.)?/, "").split("/")[0]}
              </a>
            ) : (
              recipe.source
            )}
          </p>
        )}
      </div>
    </article>
  );
}

export default function Recipes() {
  const { data: recipes, error, reload } = usePolling("/recipes");
  const { data: categories, reload: reloadCategories } = usePolling("/recipe-categories");
  const [filter, setFilter] = useState("");
  const [query, setQuery] = useState("");
  const [openId, setOpenId] = useState(null);
  // null = formularz zamknięty; {} = nowy; przepis = edycja.
  const [editing, setEditing] = useState(null);
  const [managingCategories, setManagingCategories] = useState(false);

  const byKey = Object.fromEntries((categories ?? []).map((c) => [c.key, c]));
  const open = (recipes ?? []).find((r) => r.id === openId);

  async function remove(recipe) {
    if (!window.confirm(`Usunąć przepis „${recipe.title}”?`)) return;
    await api.del(`/recipes/${recipe.id}`);
    setOpenId(null);
    reload();
  }

  const form = editing && (
    <RecipeForm
      recipe={editing}
      categories={categories ?? []}
      onClose={() => setEditing(null)}
      onSaved={(saved) => {
        setEditing(null);
        setOpenId(saved.id);
        reload();
      }}
    />
  );

  if (open) {
    return (
      <section className="recipes">
        <RecipeDetail
          recipe={open}
          category={byKey[open.category]}
          onBack={() => setOpenId(null)}
          onEdit={() => setEditing(open)}
          onDelete={() => remove(open)}
        />
        {form}
      </section>
    );
  }

  const q = query.trim().toLocaleLowerCase("pl");
  const visible = (recipes ?? []).filter(
    (r) =>
      (!filter || r.category === filter) &&
      (!q ||
        r.title.toLocaleLowerCase("pl").includes(q) ||
        r.ingredients.some((i) => i.toLocaleLowerCase("pl").includes(q)))
  );

  return (
    <section className="recipes">
      <div className="recipes-toolbar">
        <div className="segmented" role="tablist">
          {[{ key: "", label: "Wszystkie" }, ...(categories ?? [])].map((c) => (
            <button
              key={c.key}
              type="button"
              role="tab"
              aria-selected={filter === c.key}
              className={filter === c.key ? "active" : ""}
              onClick={() => setFilter(c.key)}
            >
              {c.label}
            </button>
          ))}
        </div>
        <input
          className="input recipes-search"
          type="search"
          placeholder="Szukaj (nazwa lub składnik)…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button className="btn" onClick={() => setManagingCategories(true)}>
          Kategorie
        </button>
        <button className="btn primary" onClick={() => setEditing({ category: filter || undefined })}>
          + Dodaj przepis
        </button>
      </div>

      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}
      {recipes && !visible.length && (
        <p className="empty">{recipes.length ? "Brak pasujących przepisów." : "Nie ma jeszcze przepisów."}</p>
      )}

      <div className="recipe-grid">
        {visible.map((r) => (
          <button key={r.id} className="recipe-card card" onClick={() => setOpenId(r.id)}>
            <RecipeImage recipe={r} category={byKey[r.category]} className="recipe-card-image" />
            <span className="recipe-card-title">{r.title}</span>
            <span className="muted">
              {byKey[r.category]?.label ?? r.category}
              {r.servings && ` · ${r.servings}`}
            </span>
          </button>
        ))}
      </div>
      {form}
      {managingCategories && (
        <RecipeCategories
          categories={categories ?? []}
          onChanged={reloadCategories}
          onClose={() => setManagingCategories(false)}
        />
      )}
    </section>
  );
}
