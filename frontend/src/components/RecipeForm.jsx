import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const MAX_SIDE = 1280;

/** Zmniejsza zdjęcie w przeglądarce (dłuższy bok ≤ 1280 px, JPEG) — zdjęcia z telefonu mają po kilka MB. */
function resizeImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(1, MAX_SIDE / Math.max(img.width, img.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
      URL.revokeObjectURL(url);
      resolve(canvas.toDataURL("image/jpeg", 0.85));
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("Nie udało się wczytać zdjęcia"));
    };
    img.src = url;
  });
}

/** Okno dodawania / edycji przepisu. `recipe` z `id` = edycja, bez = nowy. */
export default function RecipeForm({ recipe, categories, onClose, onSaved }) {
  const isEdit = Boolean(recipe.id);
  const [title, setTitle] = useState(recipe.title ?? "");
  const [category, setCategory] = useState(recipe.category ?? categories[0]?.key ?? "zupy");
  const [servings, setServings] = useState(recipe.servings ?? "");
  const [source, setSource] = useState(recipe.source ?? "");
  const [ingredients, setIngredients] = useState((recipe.ingredients ?? []).join("\n"));
  const [steps, setSteps] = useState(recipe.steps?.length ? recipe.steps : [""]);
  // undefined = zdjęcie bez zmian, "" = usunięte, data URL = nowe.
  const [image, setImage] = useState(undefined);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);
  const fileRef = useRef(null);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const preview =
    image !== undefined ? image : recipe.has_image ? `/api/recipes/${recipe.id}/image?v=${recipe.image_version}` : "";

  async function pickImage(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    try {
      setImage(await resizeImage(file));
    } catch (err) {
      setError(err.message);
    }
  }

  const setStep = (i, value) => setSteps((s) => s.map((v, j) => (j === i ? value : v)));
  const removeStep = (i) => setSteps((s) => (s.length > 1 ? s.filter((_, j) => j !== i) : [""]));

  async function save(e) {
    e.preventDefault();
    if (!title.trim()) return;
    setSaving(true);
    setError(null);
    const body = {
      title: title.trim(),
      category,
      servings,
      source,
      ingredients: ingredients.split("\n"),
      steps,
      ...(image !== undefined && { image }),
    };
    try {
      const saved = isEdit ? await api.put(`/recipes/${recipe.id}`, body) : await api.post("/recipes", body);
      onSaved(saved);
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form className="modal card recipe-form" onSubmit={save} aria-label={isEdit ? "Edytuj przepis" : "Nowy przepis"}>
        <h3>{isEdit ? "Edytuj przepis" : "Nowy przepis"}</h3>

        <label className="field">
          <span>Nazwa</span>
          <input
            className="input"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={200}
            placeholder="np. Zupa pomidorowa"
            autoFocus={!isEdit}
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

        {error && <div className="error">{error}</div>}
        <div className="modal-actions">
          <span className="spacer" />
          <button type="button" className="btn" onClick={onClose}>
            Anuluj
          </button>
          <button className="btn primary" disabled={saving || !title.trim()}>
            {saving ? "Zapisuję…" : "Zapisz"}
          </button>
        </div>
      </form>
    </div>
  );
}
