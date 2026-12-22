import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";

const dateFmt = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric" });
const fmt = (iso) => (iso ? dateFmt.format(new Date(`${iso}T12:00:00`)) : "—");

export default function Chores({ version, onChange }) {
  const { data: intervals } = usePolling("/intervals");
  const { data: chores, error, reload } = usePolling("/chores", version);
  const [name, setName] = useState("");
  const [newInterval, setNewInterval] = useState("monthly");

  async function refresh() {
    await reload();
    onChange();
  }

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    await api.post("/chores", { name: name.trim(), interval: newInterval });
    setName("");
    refresh();
  }

  async function toggle(chore) {
    await api.post(`/chores/${chore.id}/${chore.done ? "undo" : "done"}`);
    refresh();
  }

  async function changeInterval(chore, value) {
    await api.patch(`/chores/${chore.id}`, { interval: value });
    refresh();
  }

  async function remove(chore) {
    if (!window.confirm(`Usunąć czynność „${chore.name}”?`)) return;
    await api.del(`/chores/${chore.id}`);
    refresh();
  }

  return (
    <section className="chores">
      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}

      <div className="card">
        <ul className="list">
          {(chores ?? []).map((c) => (
            <li key={c.id} className={`chore ${c.overdue ? "overdue" : ""} ${c.done ? "done" : ""}`}>
              <button
                className="item-main"
                onClick={() => toggle(c)}
                title={c.done ? "Cofnij odznaczenie" : "Oznacz jako wykonane"}
              >
                <span className={`checkbox ${c.done ? "checked" : ""}`}>{c.done ? "✓" : ""}</span>
                <span className="chore-text">
                  <span className="item-name">{c.name}</span>
                  <span className="muted">
                    Ostatnio: {fmt(c.last_done)} · {c.overdue ? "Termin minął: " : "Następnie: "}
                    {fmt(c.due_date)}
                  </span>
                </span>
              </button>
              <select
                className="select"
                value={c.interval}
                onChange={(e) => changeInterval(c, e.target.value)}
                aria-label="Interwał"
              >
                {(intervals ?? []).map((i) => (
                  <option key={i.key} value={i.key}>
                    {i.label}
                  </option>
                ))}
              </select>
              <button className="icon-btn" onClick={() => remove(c)} aria-label="Usuń">
                ✕
              </button>
            </li>
          ))}
        </ul>
      </div>

      <form className="card add-form" onSubmit={add}>
        <h3>Nowa czynność</h3>
        <div className="add-row">
          <input
            className="input"
            placeholder="Nazwa czynności"
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={200}
          />
          <select className="select" value={newInterval} onChange={(e) => setNewInterval(e.target.value)}>
            {(intervals ?? []).map((i) => (
              <option key={i.key} value={i.key}>
                {i.label}
              </option>
            ))}
          </select>
          <button className="btn primary" disabled={!name.trim()}>
            Dodaj
          </button>
        </div>
      </form>
    </section>
  );
}
