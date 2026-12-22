import { usePolling } from "../usePolling.js";

/** Wybór przypomnienia; `value` = liczba dni albo null (bez przypomnienia). Opcje z reminder_options.json. */
export default function ReminderSelect({ value, onChange }) {
  const { data: options } = usePolling("/reminder-options");
  return (
    <select
      className="select"
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
    >
      <option value="">bez przypomnienia</option>
      {(options ?? []).map((o) => (
        <option key={o.days} value={o.days}>
          {o.label}
        </option>
      ))}
    </select>
  );
}
