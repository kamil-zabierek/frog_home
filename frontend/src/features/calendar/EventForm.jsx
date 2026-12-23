import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation, useRecurrences } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Modal from "../../components/Modal.jsx";
import ReminderSelect from "../../components/ReminderSelect.jsx";
import { defaultKey } from "../../lib/defaults.js";

/** Okno dodawania / edycji wydarzenia. `event` z `id` = edycja, bez = nowe. */
export default function EventForm({ event, people, onClose }) {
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
  const [recurrence, setRecurrence] = useState(event.recurrence ?? "");
  const [repeatUntil, setRepeatUntil] = useState(event.repeat_until ?? "");
  const { data: recurrences = [] } = useRecurrences();

  const options = { inlineError: true, onSuccess: onClose };
  const save = useApiMutation(
    (payload) => (isEdit ? api.put(`/events/${event.id}`, payload) : api.post("/events", payload)),
    options,
  );
  const remove = useApiMutation(() => api.del(`/events/${event.id}`), options);
  const busy = save.isPending || remove.isPending;

  function changeStartDate(value) {
    setStartDate(value);
    // Koniec nie może być przed początkiem — przesuwamy go razem z początkiem.
    if (!endDate || endDate < value) setEndDate(value);
  }

  function submit(e) {
    e.preventDefault();
    if (!title.trim()) return;
    save.mutate({
      title: title.trim(),
      person,
      start_date: startDate,
      end_date: endDate || startDate,
      start_time: allDay || !startTime ? null : startTime,
      end_time: allDay || !endTime ? null : endTime,
      note: note.trim(),
      reminder_days: reminder,
      recurrence: recurrence || null,
      repeat_until: recurrence && repeatUntil ? repeatUntil : null,
    });
  }

  function confirmRemove() {
    const what = event.recurrence ? "wydarzenie cykliczne (wszystkie powtórzenia)" : "wydarzenie";
    if (window.confirm(`Usunąć ${what} „${event.title}”?`)) remove.mutate();
  }

  return (
    <Modal title={isEdit ? "Edytuj wydarzenie" : "Nowe wydarzenie"} onClose={onClose} onSubmit={submit}>
      <label className="field">
        <span>Co</span>
        <input
          className="input"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          maxLength={200}
          placeholder="np. Dentysta"
          data-autofocus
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
            <input type="time" className="input" value={endTime} onChange={(e) => setEndTime(e.target.value)} />
          </label>
        </div>
      )}

      <div className="field-row">
        <label className="field">
          <span>Powtarzaj</span>
          <select className="select" value={recurrence} onChange={(e) => setRecurrence(e.target.value)}>
            <option value="">nie powtarzaj</option>
            {recurrences.map((r) => (
              <option key={r.key} value={r.key}>
                {r.label}
              </option>
            ))}
          </select>
        </label>
        {recurrence && (
          <label className="field">
            <span>Powtarzaj do (opcjonalnie)</span>
            <input
              type="date"
              className="input"
              value={repeatUntil}
              min={startDate}
              onChange={(e) => setRepeatUntil(e.target.value)}
            />
          </label>
        )}
      </div>
      {isEdit && event.recurrence && <p className="muted field-hint">Zmiany dotyczą wszystkich powtórzeń.</p>}

      <label className="field">
        <span>Przypomnienie</span>
        <ReminderSelect value={reminder} onChange={setReminder} />
      </label>

      <label className="field">
        <span>Notatka</span>
        <textarea className="input" rows={2} value={note} onChange={(e) => setNote(e.target.value)} maxLength={1000} />
      </label>

      <ErrorMessage error={save.error ?? remove.error} />

      <div className="modal-actions">
        {isEdit && (
          <button type="button" className="btn danger" onClick={confirmRemove} disabled={busy}>
            Usuń
          </button>
        )}
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={busy || !title.trim()}>
          Zapisz
        </button>
      </div>
    </Modal>
  );
}
