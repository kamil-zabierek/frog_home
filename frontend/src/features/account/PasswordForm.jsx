import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Modal from "../../components/Modal.jsx";
import { MIN_PASSWORD } from "../../lib/constants.js";

/** Okno zmiany hasła zalogowanego użytkownika. */
export default function PasswordForm({ onClose }) {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [repeat, setRepeat] = useState("");
  const change = useApiMutation(() => api.post("/auth/password", { current_password: current, new_password: next }), {
    inlineError: true,
  });

  function submit(e) {
    e.preventDefault();
    if (next === repeat) change.mutate();
  }

  if (change.isSuccess) {
    return (
      <Modal title="Zmiana hasła" onClose={onClose}>
        <p>Hasło zmienione. Inne urządzenia zostały wylogowane.</p>
        <div className="modal-actions">
          <span className="spacer" />
          <button type="button" className="btn primary" onClick={onClose} data-autofocus>
            OK
          </button>
        </div>
      </Modal>
    );
  }

  return (
    <Modal title="Zmiana hasła" onClose={onClose} onSubmit={submit}>
      <label className="field">
        <span>Obecne hasło</span>
        <input
          className="input"
          type="password"
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
          autoComplete="current-password"
          data-autofocus
        />
      </label>
      <label className="field">
        <span>Nowe hasło (min. {MIN_PASSWORD} znaków)</span>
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
      {repeat !== "" && next !== repeat && <div className="error">Hasła się różnią</div>}
      <ErrorMessage error={change.error} />
      <div className="modal-actions">
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button
          className="btn primary"
          disabled={change.isPending || !current || next.length < MIN_PASSWORD || next !== repeat}
        >
          Zmień hasło
        </button>
      </div>
    </Modal>
  );
}
