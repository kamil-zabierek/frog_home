import { useEffect, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";
import Modal from "./Modal.jsx";
import ReminderSelect from "./ReminderSelect.jsx";
import { addDays, toIso } from "../calendarDates.js";

const ONCE = "once";
const FILTERS = [
  { key: "upcoming", label: "Najbliższe" },
  { key: "recurring", label: "Cykliczne" },
  { key: "all", label: "Wszystkie" },
];
const EMPTY = {
  upcoming: "Nic do zrobienia w najbliższym tygodniu 🎉",
  recurring: "Brak czynności cyklicznych.",
  all: "Brak czynności.",
};

/** Najbliższe: termin w ciągu 7 dni (także po terminie) albo jednorazowe bez terminu. */
function isUpcoming(chore, horizonIso) {
  if (chore.due_date === null) return chore.interval === ONCE;
  return !chore.done && chore.due_date <= horizonIso;
}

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
              {interval === ONCE ? "Bez terminu" : "Licz z interwału"}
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

/** Okno dodawania nowej czynności. */
function NewChoreDialog({ people, intervalOptions, onClose, onAdded }) {
  const [name, setName] = useState("");
  // Bez wartości domyślnej — interwał trzeba świadomie wybrać.
  const [interval, setIntervalKey] = useState("");
  const [due, setDue] = useState("");
  const [person, setPerson] = useState(null);
  const [inCalendar, setInCalendar] = useState(false);
  const [reminder, setReminder] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function save(e) {
    e.preventDefault();
    if (!name.trim() || !interval) return;
    setSaving(true);
    setError(null);
    try {
      await api.post("/chores", {
        name: name.trim(),
        interval,
        due_date: due || null,
        person,
        in_calendar: inCalendar,
        reminder_days: reminder,
      });
      onAdded();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <Modal title="Nowa czynność" onClose={onClose} onSubmit={save}>
      <label className="field">
        <span>Nazwa</span>
        <input className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} autoFocus />
      </label>
      <label className="field">
        <span>Interwał</span>
        <select
          className={`select ${interval ? "" : "unset"}`}
          value={interval}
          onChange={(e) => setIntervalKey(e.target.value)}
          required
        >
          <option value="" disabled>
            — wybierz interwał —
          </option>
          {intervalOptions}
        </select>
      </label>
      <label className="field">
        <span>Konkretny termin (opcjonalnie)</span>
        <input type="date" className="input" value={due} onChange={(e) => setDue(e.target.value)} />
      </label>
      <div className="field-row">
        <label className="field">
          <span>Kategoria (opcjonalnie)</span>
          <PersonSelect people={people} value={person} onChange={setPerson} />
        </label>
        <label className="field">
          <span>Przypomnienie</span>
          <ReminderSelect value={reminder} onChange={setReminder} />
        </label>
      </div>
      <label className="check">
        <input type="checkbox" checked={inCalendar} onChange={(e) => setInCalendar(e.target.checked)} />
        Pokaż w kalendarzu
      </label>
      {error && <div className="error">{error}</div>}
      <div className="modal-actions">
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={saving || !name.trim() || !interval}>
          Dodaj
        </button>
      </div>
    </Modal>
  );
}

// Jednorazowa po wykonaniu znika z listy — pytamy, żeby nie skasować jej przypadkiem.
function confirmOnce(chore) {
  return chore.interval !== ONCE || window.confirm(`Wykonano „${chore.name}”? Czynność zniknie z listy.`);
}

export default function Chores({ version, onChange }) {
  const { data: intervals } = usePolling("/intervals");
  const { data: people } = usePolling("/calendar/people");
  const { data: chores, error, reload } = usePolling("/chores", version);
  const [adding, setAdding] = useState(false);
  // Czynność z rozwiniętymi ustawieniami (termin, kategoria, kalendarz).
  const [expanded, setExpanded] = useState(null);
  const [filter, setFilter] = useState("upcoming");

  const personMap = Object.fromEntries((people ?? []).map((p) => [p.key, p]));

  async function refresh() {
    await reload();
    onChange();
  }

  // „Wykonano” zawsze zapisuje dzisiejszą datę — także gdy czynność jest już zaznaczona
  // (robisz ją częściej niż interwał), bez odznaczania i ponownego zaznaczania.
  async function markDone(chore) {
    if (!confirmOnce(chore)) return;
    await api.post(`/chores/${chore.id}/done`);
    refresh();
  }

  // Checkbox: zaznaczenie = wykonano dziś, odznaczenie = cofnij (np. kliknięte przez pomyłkę).
  async function toggle(chore) {
    if (!chore.done && !confirmOnce(chore)) return;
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

  const horizon = toIso(addDays(new Date(), 7));
  const visible = (chores ?? []).filter((c) =>
    filter === "upcoming" ? isUpcoming(c, horizon) : filter === "recurring" ? c.interval !== ONCE : true
  );
  if (filter === "upcoming") {
    // Najpierw najpilniejsze; jednorazowe bez terminu na końcu.
    visible.sort((a, b) => (a.due_date ?? "9999").localeCompare(b.due_date ?? "9999"));
  }

  const intervalOptions = (intervals ?? []).map((i) => (
    <option key={i.key} value={i.key}>
      {i.label}
    </option>
  ));

  return (
    <section className="chores">
      {error && <div className="error">Brak połączenia z serwerem: {error}</div>}

      <div className="chore-toolbar">
        <div className="segmented chore-filters" role="tablist">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              type="button"
              role="tab"
              aria-selected={filter === f.key}
              className={filter === f.key ? "active" : ""}
              onClick={() => setFilter(f.key)}
            >
              {f.label}
            </button>
          ))}
        </div>
        <span className="spacer" />
        <button className="btn primary" onClick={() => setAdding(true)}>
          + Dodaj
        </button>
      </div>

      <div className="card">
        {chores && !visible.length && <p className="empty">{EMPTY[filter]}</p>}
        <ul className="list">
          {visible.map((c) => {
            const person = personMap[c.person];
            const open = expanded === c.id;
            return (
              <li key={c.id} className={`chore ${c.overdue ? "overdue" : ""} ${c.done ? "done" : ""}`}>
                <div className="item-main chore-main">
                  <button
                    className={`checkbox ${c.done ? "checked" : ""}`}
                    onClick={() => toggle(c)}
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
                    {c.interval === ONCE ? (
                      <span className="muted">
                        Jednorazowa ·{" "}
                        {c.due_date ? `${c.overdue ? "Termin minął: " : "Termin: "}${fmt(c.due_date)}` : "bez terminu"}
                      </span>
                    ) : (
                      <span className="muted">
                        {c.interval_label} · Ostatnio: {fmt(c.last_done)} ·{" "}
                        {c.overdue ? "Termin minął: " : "Następnie: "}
                        {fmt(c.due_date)}
                        {c.due_manual && " (ustawiony ręcznie)"}
                      </span>
                    )}
                  </span>
                </div>
                <button
                  className={`btn small chore-done-btn ${c.overdue ? "primary" : ""}`}
                  onClick={() => markDone(c)}
                  title={c.interval === ONCE ? "Wykonane — czynność zniknie z listy" : "Zapisz dzisiejszą datę wykonania"}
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

      {adding && (
        <NewChoreDialog
          people={people ?? []}
          intervalOptions={intervalOptions}
          onClose={() => setAdding(false)}
          onAdded={() => {
            setAdding(false);
            refresh();
          }}
        />
      )}
    </section>
  );
}
