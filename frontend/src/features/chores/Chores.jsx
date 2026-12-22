import { useState } from "react";
import { useChores } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Segmented from "../../components/Segmented.jsx";
import ChoreItem from "./ChoreItem.jsx";
import { EMPTY_TEXT, FILTERS, visibleChores } from "./chores.js";
import NewChoreDialog from "./NewChoreDialog.jsx";

export default function Chores() {
  const { data: chores, error } = useChores();
  const [adding, setAdding] = useState(false);
  // Czynność z rozwiniętym edytorem.
  const [expanded, setExpanded] = useState(null);
  const [filter, setFilter] = useState("upcoming");
  const visible = visibleChores(chores ?? [], filter);

  return (
    <section className="chores">
      <ErrorMessage error={error} prefix="Brak połączenia z serwerem" />

      <div className="chore-toolbar">
        <Segmented options={FILTERS} value={filter} onChange={setFilter} className="chore-filters" />
        <span className="spacer" />
        <button className="btn primary" onClick={() => setAdding(true)}>
          + Dodaj
        </button>
      </div>

      <div className="card">
        {chores && !visible.length && <p className="empty">{EMPTY_TEXT[filter]}</p>}
        <ul className="list">
          {visible.map((c) => (
            <ChoreItem
              key={c.id}
              chore={c}
              expanded={expanded === c.id}
              onToggleExpanded={() => setExpanded(expanded === c.id ? null : c.id)}
            />
          ))}
        </ul>
      </div>

      {adding && <NewChoreDialog onClose={() => setAdding(false)} />}
    </section>
  );
}
