import { imageUrl } from "./recipes.js";

/** Zdjęcie przepisu, a bez zdjęcia — emoji jego kategorii. */
export default function RecipeImage({ recipe, category, className }) {
  return recipe.has_image ? (
    <img src={imageUrl(recipe)} alt="" className={className} loading="lazy" />
  ) : (
    <div className={`${className} recipe-placeholder`} aria-hidden="true">
      {category?.emoji}
    </div>
  );
}
