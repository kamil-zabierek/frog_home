import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation, useRecipeCategories, useRecipes } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Segmented from "../../components/Segmented.jsx";
import RecipeCategories from "./RecipeCategories.jsx";
import RecipeDetail from "./RecipeDetail.jsx";
import RecipeForm from "./RecipeForm.jsx";
import RecipeImage from "./RecipeImage.jsx";
import { filterRecipes } from "./recipes.js";

export default function Recipes() {
  const { data: recipes, error } = useRecipes();
  const { data: categories = [] } = useRecipeCategories();
  const [filter, setFilter] = useState("");
  const [query, setQuery] = useState("");
  const [openId, setOpenId] = useState(null);
  // null = formularz zamknięty; {} = nowy; przepis = edycja.
  const [editing, setEditing] = useState(null);
  const [managingCategories, setManagingCategories] = useState(false);
  const remove = useApiMutation((recipe) => api.del(`/recipes/${recipe.id}`), {
    onSuccess: () => setOpenId(null),
  });

  const byKey = Object.fromEntries(categories.map((c) => [c.key, c]));
  const open = (recipes ?? []).find((r) => r.id === openId);

  const form = editing && (
    <RecipeForm
      recipe={editing}
      categories={categories}
      onClose={() => setEditing(null)}
      onSaved={(saved) => {
        setEditing(null);
        setOpenId(saved.id);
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
          onDelete={() => window.confirm(`Usunąć przepis „${open.title}”?`) && remove.mutate(open)}
        />
        {form}
      </section>
    );
  }

  const visible = filterRecipes(recipes ?? [], filter, query);

  return (
    <section className="recipes">
      <div className="recipes-toolbar">
        <Segmented options={[{ key: "", label: "Wszystkie" }, ...categories]} value={filter} onChange={setFilter} />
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

      <ErrorMessage error={error} prefix="Brak połączenia z serwerem" />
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
      {managingCategories && <RecipeCategories categories={categories} onClose={() => setManagingCategories(false)} />}
    </section>
  );
}
