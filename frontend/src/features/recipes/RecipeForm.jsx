import { useRef, useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Modal from "../../components/Modal.jsx";
import { imageUrl, resizeImage } from "./recipes.js";

/** Okno dodawania / edycji przepisu. `recipe` z `id` = edycja, bez = nowy. */
export default function RecipeForm({ recipe, categories, onClose, onSaved }) {
  const isEdit = Boolean(recipe.id);
  const [title, setTitle] = useState(recipe.title ?? "");
  const [category, setCategory] = useState(recipe.category ?? categories[0]?.key ?? "");
  const [servings, setServings] = useState(recipe.servings ?? "");
  const [source, setSource] = useState(recipe.source ?? "");
  const [ingredients, setIngredients] = useState((recipe.ingredients ?? []).join("\n"));
  const [steps, setSteps] = useState(recipe.steps?.length ? recipe.steps : [""]);
  // undefined = zdjęcie bez zmian, "" = usunięte, data URL = nowe.
  const [image, setImage] = useState(undefined);
  const [imageError, setImageError] = useState(null);
  const fileRef = useRef(null);

  const save = useApiMutation(
    (body) => (isEdit ? api.put(`/recipes/${recipe.id}`, body) : api.post("/recipes", body)),
    { inlineError: true, onSuccess: onSaved },
  );

  const preview = image !== undefined ? image : recipe.has_image ? imageUrl(recipe) : "";

  async function pickImage(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setImageError(null);
    try {
      setImage(await resizeImage(file));
    } catch (err) {
      setImageError(err.message);
    }
  }

  const setStep = (i, value) => setSteps((s) => s.map((v, j) => (j === i ? value : v)));
  const removeStep = (i) => setSteps((s) => (s.length > 1 ? s.filter((_, j) => j !== i) : [""]));

  function submit(e) {
    e.preventDefault();
    if (!title.trim()) return;
    save.mutate({
      title: title.trim(),
      category,
      servings,
      source,
      ingredients: ingredients.split("\n"),
      steps,
      ...(image !== undefined && { image }),
    });
  }

  return (
    <Modal
      title={isEdit ? "Edytuj przepis" : "Nowy przepis"}
      onClose={onClose}
      onSubmit={submit}
      className="recipe-form"
    >
      <label className="field">
        <span>Nazwa</span>
        <input
          className="input"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          placeholder="np. Zupa pomidorowa"
          data-autofocus={!isEdit || undefined}
        />
      </label>

      <div className="field-row">
        <label className="field">
          <span>Kategoria</span>
          <select className="select" value={category} onChange={(e) => setCategory(e.target.value)}>
            {categories.map((c) => (
              <option key={c.key} value={c.key}>
                {c.label}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Porcje (opcjonalnie)</span>
          <input
            className="input"
            value={servings}
            onChange={(e) => setServings(e.target.value)}
            maxLength={60}
            placeholder="np. 4 porcje"
          />
        </label>
      </div>

      <div className="field">
        <span>Zdjęcie</span>
        {preview && <img src={preview} alt="" className="recipe-form-image" />}
        <div className="modal-actions">
          <button type="button" className="btn" onClick={() => fileRef.current.click()}>
            {preview ? "Zmień zdjęcie" : "📷 Dodaj zdjęcie"}
          </button>
          {preview && (
            <button type="button" className="btn danger" onClick={() => setImage("")}>
              Usuń zdjęcie
            </button>
          )}
        </div>
        <input ref={fileRef} type="file" accept="image/*" hidden onChange={pickImage} />
      </div>

      <label className="field">
        <span>Składniki — każdy w osobnej linii</span>
        <textarea
          className="input"
          rows={6}
          value={ingredients}
          onChange={(e) => setIngredients(e.target.value)}
          placeholder={"500 g mąki\n2 jajka\nszczypta soli"}
        />
      </label>

      <div className="field">
        <span>Kroki</span>
        <ol className="recipe-form-steps">
          {steps.map((step, i) => (
            <li key={i}>
              <span className="step-num">{i + 1}.</span>
              <textarea
                className="input"
                rows={2}
                value={step}
                onChange={(e) => setStep(i, e.target.value)}
                placeholder={`Krok ${i + 1}`}
              />
              <button type="button" className="icon-btn small" onClick={() => removeStep(i)} aria-label="Usuń krok">
                ✕
              </button>
            </li>
          ))}
        </ol>
        <button type="button" className="btn" onClick={() => setSteps((s) => [...s, ""])}>
          + Dodaj krok
        </button>
      </div>

      <label className="field">
        <span>Źródło (opcjonalnie)</span>
        <input
          className="input"
          value={source}
          onChange={(e) => setSource(e.target.value)}
          maxLength={500}
          placeholder="np. adres strony z przepisem"
        />
      </label>

      <ErrorMessage error={imageError ?? save.error} />
      <div className="modal-actions">
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={save.isPending || !title.trim()}>
          {save.isPending ? "Zapisuję…" : "Zapisz"}
        </button>
      </div>
    </Modal>
  );
}
