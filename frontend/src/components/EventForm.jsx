import { useEffect, useState } from "react";
import { api } from "../api.js";
import ReminderSelect from "./ReminderSelect.jsx";
import { defaultKey } from "../defaults.js";

/** Okno dodawania / edycji wydarzenia. `event` z `id` = edycja, bez = nowe. */
export default function EventForm({ event, people, onClose, onSaved }) {
  const isEdit = Boolean(event.id);
  const [title, setTitle] = useState(event.title ?? "");
  const [person, setPerson] = useState(event.person ?? defaultKey(people));
  const [startDate, setStartDate] = useState(event.start_date);
  const [endDate, setEndDate] = useState(event.end_date ?? event.start_date);
  const [allDay, setAllDay] = useState(isEdit ? !event.start_time : true);
  const [startTime, setStartTime] = useState(event.start_time ?? "");
  const [endTime, setEndTime] = useState(event.end_time ?? "");
  const [note, setNote] = useState(event.note ?? "");
  const [reminder, setReminder] = useState(event.reminder_days ?? null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  function changeStartDate(value) {
    setStartDate(value);
    // Koniec nie może być przed początkiem — przesuwamy go razem z początkiem.
    if (!endDate || endDate < value) setEndDate(value);
  }

  async function save(e) {
    e.preventDefault();
    if (!title.trim()) return;
    setSaving(true);
    setError(null);
    const payload = {
      title: title.trim(),
      person,
      start_date: startDate,
      end_date: endDate || startDate,
      start_time: allDay || !startTime ? null : startTime,
      end_time: allDay || !endTime ? null : endTime,
      note: note.trim(),
      reminder_days: reminder,
    };
    try {
      if (isEdit) await api.put(`/events/${event.id}`, payload);
      else await api.post("/events", payload);
      onSaved();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Usunąć wydarzenie „${event.title}”?`)) return;
    setSaving(true);
    try {
      await api.del(`/events/${event.id}`);
      onSaved();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form className="modal card" onSubmit={save} aria-label={isEdit ? "Edytuj wydarzenie" : "Nowe wydarzenie"}>
        <h3>{isEdit ? "Edytuj wydarzenie" : "Nowe wydarzenie"}</h3>

        <label className="field">
          <span>Co</span>
          <input
            className="input"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            maxLength={200}
            placeholder="np. Dentysta"
            autoFocus
          />
        </label>

        <div className="field">
          <span>Kto</span>
          <div className="person-picker" role="radiogroup" aria-label="Kto">
            {people.map((p) => (
              <button
                key={p.key}
                type="button"
                role="radio"
                aria-checked={person === p.key}
                className={`person-chip ${person === p.key ? "selected" : ""}`}
                style={{ "--c": p.color }}
                onClick={() => setPerson(p.key)}
              >
                <span className="legend-dot" />
                {p.label}
              </button>
            ))}
          </div>
        </div>

        <div className="field-row">
          <label className="field">
            <span>Od</span>
            <input
              type="date"
              className="input"
              value={startDate}
              onChange={(e) => changeStartDate(e.target.value)}
              required
            />
          </label>
          <label className="field">
            <span>Do</span>
            <input
              type="date"
              className="input"
              value={endDate}
              min={startDate}
              onChange={(e) => setEndDate(e.target.value)}
            />
          </label>
        </div>

        <label className="check">
          <input type="checkbox" checked={allDay} onChange={(e) => setAllDay(e.target.checked)} />
          Cały dzień
        </label>

        {!allDay && (
          <div className="field-row">
            <label className="field">
              <span>Godzina od</span>
              <input
                type="time"
                className="input"
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                required
              />
            </label>
            <label className="field">
              <span>Godzina do</span>
              <input
                type="time"
                className="input"
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
              />
            </label>
          </div>
        )}

        <label className="field">
          <span>Przypomnienie</span>
          <ReminderSelect value={reminder} onChange={setReminder} />
        </label>

        <label className="field">
          <span>Notatka</span>
          <textarea
            className="input"
            rows={2}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            maxLength={1000}
          />
        </label>

        {error && <div className="error">{error}</div>}

        <div className="modal-actions">
          {isEdit && (
            <button type="button" className="btn danger" onClick={remove} disabled={saving}>
              Usuń
            </button>
          )}
          <span className="spacer" />
          <button type="button" className="btn" onClick={onClose}>
            Anuluj
          </button>
          <button className="btn primary" disabled={saving || !title.trim()}>
            Zapisz
          </button>
        </div>
      </form>
    </div>
  );
}
