import { api } from "../../api/client.js";
import { useApiMutation, useShopping, useShoppingCategories } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import { normalize } from "../../lib/text.js";
import AddItemForm from "./AddItemForm.jsx";
import CategoryIcon from "./CategoryIcon.jsx";
import { sortByCategory } from "./shopping.js";

export default function Shopping() {
  const { data: categories = [] } = useShoppingCategories();
  const { data: items, error } = useShopping();
  const toggle = useApiMutation((item) => api.patch(`/shopping/${item.id}`, { bought: !item.bought }));
  const remove = useApiMutation((item) => api.del(`/shopping/${item.id}`));
  const clearBought = useApiMutation(() => api.del("/shopping/bought"));

  const toBuy = (items ?? []).filter((i) => !i.bought);
  const bought = (items ?? []).filter((i) => i.bought);
  // Produkty, które już są do kupienia — nie można ich dodać drugi raz.
  const onList = new Set(toBuy.map((i) => normalize(i.name)));
  const labels = Object.fromEntries(categories.map((c) => [c.key, c.label]));

  function confirmClear() {
    if (window.confirm("Usunąć wszystkie kupione produkty z listy?")) clearBought.mutate();
  }

  return (
    <section className="shopping">
      <AddItemForm categories={categories} onList={onList} />
      <ErrorMessage error={error} prefix="Brak połączenia z serwerem" />
      {items && !toBuy.length && <p className="empty">Lista zakupów jest pusta 🎉</p>}

      {toBuy.length > 0 && (
        <div className="card group">
          <ul className="list">
            {sortByCategory(toBuy, categories).map((item) => (
              <li key={item.id} className="list-item">
                <button className="item-main" onClick={() => toggle.mutate(item)}>
                  <span className="checkbox" />
                  <CategoryIcon category={item.category} categories={categories} size={28} />
                  <span className="item-name">{item.name}</span>
                </button>
                <button className="icon-btn" onClick={() => remove.mutate(item)} aria-label="Usuń">
                  ✕
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {bought.length > 0 && (
        <div className="card group bought">
          <h3 className="group-title">
            W koszyku
            <span className="count">{bought.length}</span>
            <button className="btn small" onClick={confirmClear}>
              Usuń kupione
            </button>
          </h3>
          <ul className="list">
            {bought.map((item) => (
              <li key={item.id} className="list-item done">
                <button className="item-main" onClick={() => toggle.mutate(item)}>
                  <span className="checkbox checked">✓</span>
                  <CategoryIcon category={item.category} categories={categories} size={28} />
                  <span className="item-name">{item.name}</span>
                  <span className="muted">{labels[item.category]}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
