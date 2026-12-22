import { useIntervals, usePeople } from "../../api/queries.js";
import ReminderSelect from "../../components/ReminderSelect.jsx";
import { ONCE } from "../../lib/constants.js";

function PersonSelect({ value, onChange }) {
  const { data: people = [] } = usePeople();
  return (
    <select className="select" value={value ?? ""} onChange={(e) => onChange(e.target.value || null)}>
      <option value="">— bez kategorii —</option>
      {people.map((p) => (
        <option key={p.key} value={p.key}>
          {p.label}
        </option>
      ))}
    </select>
  );
}

/**
 * Pola czynności wspólne dla edytora i okna dodawania.
 * `isNew`: interwał trzeba świadomie wybrać, pola opcjonalne są tak opisane.
 */
export default function ChoreFields({ form, onChange, isNew = false }) {
  const { data: intervals = [] } = useIntervals();
  const set = (field) => (value) => onChange({ ...form, [field]: value });

  return (
    <>
      <label className="field">
        <span>Nazwa</span>
        <input
          className="input"
          value={form.name}
          onChange={(e) => set("name")(e.target.value)}
          maxLength={200}
          data-autofocus={isNew || undefined}
        />
      </label>
      <label className="field">
        <span>Interwał</span>
        <select
          className={`select ${form.interval ? "" : "unset"}`}
          value={form.interval}
          onChange={(e) => set("interval")(e.target.value)}
          required
        >
          {isNew && (
            <option value="" disabled>
              — wybierz interwał —
            </option>
          )}
          {intervals.map((i) => (
            <option key={i.key} value={i.key}>
              {i.label}
            </option>
          ))}
        </select>
      </label>
      <label className="field due-field">
        <span>Konkretny termin{isNew && " (opcjonalnie)"}</span>
        <div className="due-row">
          <input type="date" className="input" value={form.due} onChange={(e) => set("due")(e.target.value)} />
          {form.due && !isNew && (
            <button type="button" className="btn small" onClick={() => set("due")("")}>
              {form.interval === ONCE ? "Bez terminu" : "Licz z interwału"}
            </button>
          )}
        </div>
      </label>
      <div className="field-row">
        <label className="field">
          <span>Kategoria{isNew && " (opcjonalnie)"}</span>
          <PersonSelect value={form.person} onChange={set("person")} />
        </label>
        <label className="field">
          <span>Przypomnienie</span>
          <ReminderSelect value={form.reminder} onChange={set("reminder")} />
        </label>
      </div>
      <label className="check">
        <input type="checkbox" checked={form.inCalendar} onChange={(e) => set("inCalendar")(e.target.checked)} />
        Pokaż w kalendarzu
      </label>
    </>
  );
}
