import { includesText } from "../../lib/text.js";

export const imageUrl = (recipe) => `/api/recipes/${recipe.id}/image?v=${recipe.image_version}`;

/** Przepisy z kategorii `category` ("" = wszystkie), w których nazwa lub składnik zawiera frazę. */
export function filterRecipes(recipes, category, query) {
  return recipes.filter(
    (r) =>
      (!category || r.category === category) &&
      (includesText(r.title, query) || r.ingredients.some((i) => includesText(i, query))),
  );
}

/** Źródło przepisu: dla adresu — sama domena do wyświetlenia. */
export function sourceLabel(source) {
  if (!/^https?:\/\//.test(source)) return null;
  return source.replace(/^https?:\/\/(www\.)?/, "").split("/")[0];
}

const MAX_SIDE = 1280;

/** Zmniejsza zdjęcie w przeglądarce (dłuższy bok ≤ 1280 px, JPEG) — zdjęcia z telefonu mają po kilka MB. */
export function resizeImage(file) {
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
