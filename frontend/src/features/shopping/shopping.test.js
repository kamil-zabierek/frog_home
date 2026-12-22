import { describe, expect, it } from "vitest";
import { moveItem, sortByCategory, suggestProducts } from "./shopping.js";

const products = [
  { id: 1, name: "Masło" },
  { id: 2, name: "Ser żółty" },
  { id: 3, name: "Żółtka" },
  { id: 4, name: "Żurek" },
];

describe("suggestProducts", () => {
  it("prefers names starting with the query and skips items already on the list", () => {
    expect(suggestProducts(products, "żó", new Set()).map((p) => p.id)).toEqual([3, 2]);
    expect(suggestProducts(products, "ŻÓ", new Set(["żółtka"])).map((p) => p.id)).toEqual([2]);
  });

  it("returns nothing for an empty query or an exact match", () => {
    expect(suggestProducts(products, "  ", new Set())).toEqual([]);
    expect(suggestProducts(products, "żurek", new Set())).toEqual([]);
  });
});

describe("category helpers", () => {
  const categories = [{ key: "a" }, { key: "b" }, { key: "c" }];

  it("moves a tile to another position", () => {
    expect(moveItem(categories, "c", "a").map((c) => c.key)).toEqual(["c", "a", "b"]);
  });

  it("orders items by category", () => {
    const items = [
      { id: 1, category: "c" },
      { id: 2, category: "a" },
    ];
    expect(sortByCategory(items, categories).map((i) => i.id)).toEqual([2, 1]);
  });
});
