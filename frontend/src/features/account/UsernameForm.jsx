import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import { ME_KEY, queryClient } from "../../api/queryClient.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Modal from "../../components/Modal.jsx";

/** Zmiana nazwy (loginu) zalogowanego konta. */
export default function UsernameForm({ user, onClose }) {
  const [username, setUsername] = useState(user.username);
  const trimmed = username.trim();
  const rename = useApiMutation(() => api.patch("/auth/me", { username: trimmed }), {
    inlineError: true,
    onSuccess: (saved) => {
      queryClient.setQueryData(ME_KEY, saved);
      onClose();
    },
  });

  function submit(e) {
    e.preventDefault();
    rename.mutate();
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
          data-autofocus
        />
      </label>
      <ErrorMessage error={rename.error} />
      <div className="modal-actions">
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={rename.isPending || !trimmed || trimmed === user.username}>
          Zapisz
        </button>
      </div>
    </Modal>
  );
}
