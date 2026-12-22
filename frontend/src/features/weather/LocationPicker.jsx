import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation, useLocationSearch } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";

/** Wyszukiwanie miejscowości i zapis lokalizacji (tylko administrator). */
export default function LocationPicker({ onSaved, onCancel }) {
  const [query, setQuery] = useState("");
  const [term, setTerm] = useState(null);
  const search = useLocationSearch(term);
  const choose = useApiMutation((loc) => api.put("/weather/location", loc), { inlineError: true, onSuccess: onSaved });
  const results = search.data;

  function submit(e) {
    e.preventDefault();
    setTerm(query.trim());
  }

  return (
    <div className="card weather-picker">
      <h3>Lokalizacja pogody</h3>
      <form className="add-row" onSubmit={submit}>
        <input
          className="input"
          placeholder="Wpisz miejscowość, np. Kraków"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus
        />
        <button className="btn primary" disabled={search.isFetching || query.trim().length < 2}>
          Szukaj
        </button>
        {onCancel && (
          <button type="button" className="btn" onClick={onCancel}>
            Anuluj
          </button>
        )}
      </form>
      <ErrorMessage error={search.error ?? choose.error} />
      {results?.length === 0 && <p className="muted">Nic nie znaleziono.</p>}
      {results?.length > 0 && (
        <ul className="list">
          {results.map((r) => (
            <li key={`${r.latitude},${r.longitude}`} className="list-item">
              <span className="item-main static">
                <strong>{r.name}</strong>
                <span className="muted">{r.region}</span>
              </span>
              <button className="btn small" disabled={choose.isPending} onClick={() => choose.mutate(r)}>
                Wybierz
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
