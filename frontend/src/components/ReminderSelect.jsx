export const REMINDER_OPTIONS = [
  { days: 1, label: "1 dzień przed" },
  { days: 3, label: "3 dni przed" },
  { days: 5, label: "5 dni przed" },
  { days: 7, label: "tydzień przed" },
  { days: 14, label: "2 tygodnie przed" },
];

/** Wybór przypomnienia; `value` = liczba dni albo null (bez przypomnienia). */
export default function ReminderSelect({ value, onChange }) {
  return (
    <select
      className="select"
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}
    >
      <option value="">bez przypomnienia</option>
      {REMINDER_OPTIONS.map((o) => (
        <option key={o.days} value={o.days}>
          {o.label}
        </option>
      ))}
    </select>
  );
}
