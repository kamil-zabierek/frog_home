import { useState } from "react";
import { api } from "../api.js";
import Modal from "./Modal.jsx";

/** Zmiana nazwy (loginu) zalogowanego konta. */
export default function UsernameForm({ user, onSaved, onClose }) {
  const [username, setUsername] = useState(user.username);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const trimmed = username.trim();

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onSaved(await api.patch("/auth/me", { username: trimmed }));
      onClose();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <Modal title="Zmiana nazwy" onClose={onClose} onSubmit={submit}>
      <label className="field">
        <span>Nazwa (login)</span>
        <input
          className="input"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
          autoCapitalize="none"
          maxLength={60}
          autoFocus
        />
      </label>
      {error && <div className="error">{error}</div>}
      <div className="modal-actions">
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={busy || !trimmed || trimmed === user.username}>
          Zapisz
        </button>
      </div>
    </Modal>
  );
}
