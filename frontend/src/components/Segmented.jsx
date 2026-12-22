/** Przełącznik kilku opcji (zakładki widoku, filtry). `options`: [{ key, label }]. */
export default function Segmented({ options, value, onChange, className = "", label }) {
  return (
    <div className={`segmented ${className}`} role="tablist" aria-label={label}>
      {options.map((o) => (
        <button
          key={o.key}
          type="button"
          role="tab"
          aria-selected={value === o.key}
          className={value === o.key ? "active" : ""}
          onClick={() => onChange(o.key)}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}
