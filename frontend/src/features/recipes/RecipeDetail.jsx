import { useState } from "react";
import RecipeImage from "./RecipeImage.jsx";
import { sourceLabel } from "./recipes.js";

/** Jeden przepis: zdjęcie, składniki (do odhaczania w trakcie gotowania) i kroki. */
export default function RecipeDetail({ recipe, category, onBack, onEdit, onDelete }) {
  const [done, setDone] = useState([]);
  const toggle = (i) => setDone((d) => (d.includes(i) ? d.filter((x) => x !== i) : [...d, i]));
  const domain = recipe.source && sourceLabel(recipe.source);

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
            {domain ? (
              <a href={recipe.source} target="_blank" rel="noreferrer">
                {domain}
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
