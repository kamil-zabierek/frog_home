import { api } from "../../api/client.js";
import { useApiMutation, usePeople } from "../../api/queries.js";
import { ONCE } from "../../lib/constants.js";
import ChoreEditor from "./ChoreEditor.jsx";
import { formatDate } from "./chores.js";

// Jednorazowa po wykonaniu znika z listy — pytamy, żeby nie skasować jej przypadkiem.
function confirmOnce(chore) {
  return chore.interval !== ONCE || window.confirm(`Wykonano „${chore.name}”? Czynność zniknie z listy.`);
}

function ChoreDescription({ chore }) {
  if (chore.interval === ONCE) {
    const due = chore.due_date
      ? `${chore.overdue ? "Termin minął: " : "Termin: "}${formatDate(chore.due_date)}`
      : "bez terminu";
    return <span className="muted">Jednorazowa · {due}</span>;
  }
  return (
    <span className="muted">
      {chore.interval_label} · Ostatnio: {formatDate(chore.last_done)} ·{" "}
      {chore.overdue ? "Termin minął: " : "Następnie: "}
      {formatDate(chore.due_date)}
      {chore.due_manual && " (ustawiony ręcznie)"}
    </span>
  );
}

export default function ChoreItem({ chore: c, expanded, onToggleExpanded }) {
  const { data: people = [] } = usePeople();
  const person = people.find((p) => p.key === c.person);
  const done = useApiMutation(() => api.post(`/chores/${c.id}/done`));
  const undo = useApiMutation(() => api.post(`/chores/${c.id}/undo`));
  const remove = useApiMutation(() => api.del(`/chores/${c.id}`));

  // „Wykonano” zawsze zapisuje dzisiejszą datę — także gdy czynność jest już zaznaczona
  // (robisz ją częściej niż interwał), bez odznaczania i ponownego zaznaczania.
  const markDone = () => confirmOnce(c) && done.mutate();
  // Checkbox: zaznaczenie = wykonano dziś, odznaczenie = cofnij (np. kliknięte przez pomyłkę).
  const toggle = () => (c.done ? undo.mutate() : markDone());
  const confirmRemove = () => window.confirm(`Usunąć czynność „${c.name}”?`) && remove.mutate();

  return (
    <li className={`chore ${c.overdue ? "overdue" : ""} ${c.done ? "done" : ""}`}>
      <div className="item-main chore-main">
        <button
          className={`checkbox ${c.done ? "checked" : ""}`}
          onClick={toggle}
          aria-label={c.done ? "Cofnij odznaczenie" : "Oznacz jako wykonane"}
          title={
            c.interval === ONCE
              ? "Oznacz jako wykonane (czynność zniknie)"
              : c.done
                ? "Cofnij odznaczenie"
                : "Oznacz jako wykonane"
          }
        >
          {c.done ? "✓" : ""}
        </button>
        <span className="chore-text">
          <span className="item-name">
            {c.name}
            {person && (
              <span className="chore-person" style={{ "--c": person.color }}>
                <span className="legend-dot" />
                {person.label}
              </span>
            )}
            {c.in_calendar && (
              <span className="chore-cal" title="Widoczne w kalendarzu">
                📅
              </span>
            )}
            {c.reminder_days && (
              <span className="chore-cal" title={`Przypomnienie ${c.reminder_days} dni przed`}>
                🔔
              </span>
            )}
          </span>
          <ChoreDescription chore={c} />
        </span>
      </div>
      <button
        className={`btn small chore-done-btn ${c.overdue ? "primary" : ""}`}
        onClick={markDone}
        title={c.interval === ONCE ? "Wykonane — czynność zniknie z listy" : "Zapisz dzisiejszą datę wykonania"}
      >
        Wykonano
      </button>
      <button
        className={`icon-btn ${expanded ? "active" : ""}`}
        onClick={onToggleExpanded}
        aria-label="Edytuj czynność"
        aria-expanded={expanded}
        title="Edytuj"
      >
        ✎
      </button>
      <button className="icon-btn" onClick={confirmRemove} aria-label="Usuń">
        ✕
      </button>
      {expanded && <ChoreEditor chore={c} onClose={onToggleExpanded} />}
    </li>
  );
}
