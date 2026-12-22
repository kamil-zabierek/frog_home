import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import ReminderSelect from "./ReminderSelect.jsx";

const dateFmt = new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric" });
const fmt = (iso) => (iso ? dateFmt.format(new Date(`${iso}T12:00:00`)) : "—");

function PersonSelect({ people, value, onChange, id }) {
  return (
    <select id={id} className="select" value={value ?? ""} onChange={(e) => onChange(e.target.value || null)}>
      <option value="">— bez kategorii —</option>
      {people.map((p) => (
        <option key={p.key} value={p.key}>
          {p.label}
        </option>
      ))}
    </select>
  );
}

/** Edycja czynności: zmiany trafiają do serwera dopiero po „Zapisz”. */
function ChoreEditor({ chore, people, intervalOptions, onSave, onCancel }) {
  const [name, setName] = useState(chore.name);
  const [interval, setIntervalKey] = useState(chore.interval);
  // "" = termin liczony z interwału.
  const [due, setDue] = useState(chore.due_manual ? chore.due_date : "");
  const [person, setPerson] = useState(chore.person);
  const [inCalendar, setInCalendar] = useState(chore.in_calendar);
  const [reminder, setReminder] = useState(chore.reminder_days ?? null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const changes = {};
  if (name.trim() !== chore.name) changes.name = name.trim();
  if (interval !== chore.interval) changes.interval = interval;
  if (due !== (chore.due_manual ? chore.due_date : "")) changes.due_date = due || null;
  if ((person ?? null) !== (chore.person ?? null)) changes.person = person ?? null;
  if (inCalendar !== chore.in_calendar) changes.in_calendar = inCalendar;
  if (reminder !== (chore.reminder_days ?? null)) changes.reminder_days = reminder;
  const dirty = Object.keys(changes).length > 0;

  async function save(e) {
    e.preventDefault();
    if (!dirty || !name.trim()) return;
    setSaving(true);
    setError(null);
    try {
      await onSave(changes);
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <form className="chore-settings" onSubmit={save}>
      <label className="field">
        <span>Nazwa</span>
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} />
      </label>
      <label className="field">
        <span>Interwał</span>
        <select className="select" value={interval} onChange={(e) => setIntervalKey(e.target.value)}>
          {intervalOptions}
        </select>
      </label>
      <label className="field due-field">
        <span>Konkretny termin</span>
        <div className="due-row">
          <input type="date" className="input" value={due} onChange={(e) => setDue(e.target.value)} />
          {due && (
            <button type="button" className="btn small" onClick={() => setDue("")}>
              Licz z interwału
            </button>
          )}
        </div>
      </label>
      <label className="field">
        <span>Kategoria</span>
        <PersonSelect people={people} value={person} onChange={setPerson} />
      </label>
      <label className="field">
        <span>Przypomnienie</span>
        <ReminderSelect value={reminder} onChange={setReminder} />
      </label>
      <label className="check">
        <input type="checkbox" checked={inCalendar} onChange={(e) => setInCalendar(e.target.checked)} />
        Pokaż w kalendarzu
      </label>
      {error && <div className="error">{error}</div>}
      <div className="chore-settings-actions">
        <button type="button" className="btn" onClick={onCancel}>
          Anuluj
        </button>
        <button className="btn primary" disabled={saving || !dirty || !name.trim()}>
          Zapisz
        </button>
      </div>
    </form>
  );
}

export default function Chores({ version, onChange }) {
  const { data: intervals } = usePolling("/intervals");
  const { data: people } = usePolling("/calendar/people");
  const { data: chores, error, reload } = usePolling("/chores", version);
  const [name, setName] = useState("");
  const [newInterval, setNewInterval] = useState("monthly");
  const [newDue, setNewDue] = useState("");
  const [newPerson, setNewPerson] = useState(null);
  const [newInCalendar, setNewInCalendar] = useState(false);
  const [newReminder, setNewReminder] = useState(null);
  // Czynność z rozwiniętymi ustawieniami (termin, kategoria, kalendarz).
  const [expanded, setExpanded] = useState(null);

  const personMap = Object.fromEntries((people ?? []).map((p) => [p.key, p]));

  async function refresh() {
    await reload();
    onChange();
  }

  async function add(e) {
    e.preventDefault();
    if (!name.trim()) return;
    await api.post("/chores", {
      name: name.trim(),
      interval: newInterval,
      due_date: newDue || null,
      person: newPerson,
      in_calendar: newInCalendar,
      reminder_days: newReminder,
    });
    setName("");
    setNewDue("");
    setNewPerson(null);
    setNewInCalendar(false);
    setNewReminder(null);
    refresh();
  }

  // „Wykonano” zawsze zapisuje dzisiejszą datę — także gdy czynność jest już zaznaczona
  // (robisz ją częściej niż interwał), bez odznaczania i ponownego zaznaczania.
  async function markDone(chore) {
    await api.post(`/chores/${chore.id}/done`);
    refresh();
  }

  // Checkbox: zaznaczenie = wykonano dziś, odznaczenie = cofnij (np. kliknięte przez pomyłkę).
  async function toggle(chore) {
    await api.post(`/chores/${chore.id}/${chore.done ? "undo" : "done"}`);
    refresh();
  }

  async function saveChore(chore, changes) {
    await api.patch(`/chores/${chore.id}`, changes);
    setExpanded(null);
    refresh();
  }

  async function remove(chore) {
    if (!window.confirm(`Usunąć czynność „${chore.name}”?`)) return;
    await api.del(`/chores/${chore.id}`);
    refresh();
  }

  const intervalOptions = (intervals ?? []).map((i) => (
    <option key={i.key} value={i.key}>
      {i.label}
    </option>
  ));

  return (
    <section className="chores">
      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}

      <div className="card">
        <ul className="list">
          {(chores ?? []).map((c) => {
            const person = personMap[c.person];
            const open = expanded === c.id;
            return (
              <li key={c.id} className={`chore ${c.overdue ? "overdue" : ""} ${c.done ? "done" : ""}`}>
                <button
                  className="item-main"
                  onClick={() => toggle(c)}
                  title={c.done ? "Cofnij odznaczenie" : "Oznacz jako wykonane"}
                >
                  <span className={`checkbox ${c.done ? "checked" : ""}`}>{c.done ? "✓" : ""}</span>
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
                    <span className="muted">
                      {c.interval_label} · Ostatnio: {fmt(c.last_done)} · {c.overdue ? "Termin minął: " : "Następnie: "}
                      {fmt(c.due_date)}
                      {c.due_manual && " (ustawiony ręcznie)"}
                    </span>
                  </span>
                </button>
                <button
                  className={`btn small chore-done-btn ${c.overdue ? "primary" : ""}`}
                  onClick={() => markDone(c)}
                  title="Zapisz dzisiejszą datę wykonania"
                >
                  Wykonano
                </button>
                <button
                  className={`icon-btn ${open ? "active" : ""}`}
                  onClick={() => setExpanded(open ? null : c.id)}
                  aria-label="Edytuj czynność"
                  aria-expanded={open}
                  title="Edytuj"
                >
                  ✎
                </button>
                <button className="icon-btn" onClick={() => remove(c)} aria-label="Usuń">
                  ✕
                </button>

                {open && (
                  <ChoreEditor
                    key={c.id}
                    chore={c}
                    people={people ?? []}
                    intervalOptions={intervalOptions}
                    onSave={(changes) => saveChore(c, changes)}
                    onCancel={() => setExpanded(null)}
                  />
                )}
              </li>
            );
          })}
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
            {intervalOptions}
          </select>
          <button className="btn primary" disabled={!name.trim()}>
            Dodaj
          </button>
        </div>
        <div className="add-row chore-extra">
          <label className="field">
            <span>Konkretny termin (opcjonalnie)</span>
            <input type="date" className="input" value={newDue} onChange={(e) => setNewDue(e.target.value)} />
          </label>
          <label className="field">
            <span>Kategoria (opcjonalnie)</span>
            <PersonSelect people={people ?? []} value={newPerson} onChange={setNewPerson} />
          </label>
          <label className="field">
            <span>Przypomnienie</span>
            <ReminderSelect value={newReminder} onChange={setNewReminder} />
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={newInCalendar}
              onChange={(e) => setNewInCalendar(e.target.checked)}
            />
            Dodaj do kalendarza
          </label>
        </div>
      </form>
    </section>
  );
}
