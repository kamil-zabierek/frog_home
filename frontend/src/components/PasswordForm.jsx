import { useState } from "react";
import { api } from "../api.js";

/** Okno zmiany hasła zalogowanego użytkownika. */
export default function PasswordForm({ onClose }) {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  const mismatch = repeat !== "" && next !== repeat;

  async function submit(e) {
    e.preventDefault();
    if (next !== repeat) return;
    setBusy(true);
    setError(null);
    try {
      await api.post("/auth/password", { current_password: current, new_password: next });
      setDone(true);
    } catch (err) {
      setError(err.message.includes("at least 6") ? "Nowe hasło musi mieć co najmniej 6 znaków" : err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form className="modal card" onSubmit={submit} aria-label="Zmiana hasła">
        <h3>Zmiana hasła</h3>
        {done ? (
          <>
            <p>Hasło zmienione. Inne urządzenia zostały wylogowane.</p>
            <div className="modal-actions">
              <span className="spacer" />
              <button type="button" className="btn primary" onClick={onClose}>
                OK
              </button>
            </div>
          </>
        ) : (
          <>
            <label className="field">
              <span>Obecne hasło</span>
              <input
                className="input"
                type="password"
                value={current}
                onChange={(e) => setCurrent(e.target.value)}
                autoComplete="current-password"
                autoFocus
              />
            </label>
            <label className="field">
              <span>Nowe hasło (min. 6 znaków)</span>
              <input
                className="input"
                type="password"
                value={next}
                onChange={(e) => setNext(e.target.value)}
                autoComplete="new-password"
              />
            </label>
            <label className="field">
              <span>Powtórz nowe hasło</span>
              <input
                className="input"
                type="password"
                value={repeat}
                onChange={(e) => setRepeat(e.target.value)}
                autoComplete="new-password"
              />
            </label>
            {mismatch && <div className="error">Hasła się różnią</div>}
            {error && <div className="error">{error}</div>}
            <div className="modal-actions">
              <span className="spacer" />
              <button type="button" className="btn" onClick={onClose}>
                Anuluj
              </button>
              <button
                className="btn primary"
                disabled={busy || !current || next.length < 6 || next !== repeat}
              >
                Zmień hasło
              </button>
            </div>
          </>
        )}
      </form>
    </div>
  );
}
