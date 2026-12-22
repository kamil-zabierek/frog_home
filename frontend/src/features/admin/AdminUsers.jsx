import { useState } from "react";
import { api } from "../../api/client.js";
import { useAdminUsers, useApiMutation } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import { MIN_PASSWORD } from "../../lib/constants.js";
import Notice from "./Notice.jsx";
import { useNotice } from "./useNotice.js";

/** Formularz nowego hasła dla wybranego użytkownika (zapis dopiero przyciskiem). */
function SetPassword({ user, onDone, onCancel }) {
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const save = useApiMutation(() => api.post(`/admin/users/${user.id}/password`, { new_password: password }), {
    inlineError: true,
    onSuccess: () => onDone(`Hasło użytkownika ${user.username} zmienione.`),
  });

  function submit(e) {
    e.preventDefault();
    save.mutate();
  }

  return (
    <form className="admin-password" onSubmit={submit}>
      <input
        className="input"
        type="password"
        placeholder={`Nowe hasło (min. ${MIN_PASSWORD} znaków)`}
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoComplete="new-password"
        autoFocus
      />
      <input
        className="input"
        type="password"
        placeholder="Powtórz hasło"
        value={repeat}
        onChange={(e) => setRepeat(e.target.value)}
        autoComplete="new-password"
      />
      {repeat !== "" && repeat !== password && <div className="error">Hasła się różnią</div>}
      <ErrorMessage error={save.error} />
      <div className="admin-actions">
        <button type="button" className="btn" onClick={onCancel}>
          Anuluj
        </button>
        <button
          className="btn primary"
          disabled={save.isPending || password.length < MIN_PASSWORD || password !== repeat}
        >
          Zapisz hasło
        </button>
      </div>
    </form>
  );
}

function NewUserForm({ onAdded, onError }) {
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const add = useApiMutation(() => api.post("/admin/users", { username: name.trim(), password, is_admin: isAdmin }), {
    inlineError: true,
    onSuccess: (user) => {
      setName("");
      setPassword("");
      setIsAdmin(false);
      onAdded(`Dodano użytkownika ${user.username}.`);
    },
    onError,
  });

  function submit(e) {
    e.preventDefault();
    add.mutate();
  }

  return (
    <form className="admin-add" onSubmit={submit}>
      <h4>Dodaj użytkownika</h4>
      <div className="field-row">
        <label className="field">
          <span>Login</span>
          <input className="input" value={name} onChange={(e) => setName(e.target.value)} maxLength={60} />
        </label>
        <label className="field">
          <span>Hasło (min. {MIN_PASSWORD} znaków)</span>
          <input
            className="input"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="new-password"
          />
        </label>
      </div>
      <div className="admin-actions">
        <label className="check">
          <input type="checkbox" checked={isAdmin} onChange={(e) => setIsAdmin(e.target.checked)} />
          Administrator
        </label>
        <span className="spacer" />
        <button className="btn primary" disabled={add.isPending || !name.trim() || password.length < MIN_PASSWORD}>
          Dodaj
        </button>
      </div>
    </form>
  );
}

export default function AdminUsers({ me }) {
  const { data: users = [], error } = useAdminUsers();
  const [passwordFor, setPasswordFor] = useState(null);
  const notice = useNotice();
  const action = { inlineError: true, onError: notice.error };
  const setRole = useApiMutation((u) => api.patch(`/admin/users/${u.id}`, { is_admin: !u.is_admin }), {
    ...action,
    onSuccess: (u) => notice.info(`${u.username}: ${u.is_admin ? "administrator" : "zwykły użytkownik"}.`),
  });
  const remove = useApiMutation((u) => api.del(`/admin/users/${u.id}`), {
    ...action,
    onSuccess: (_, u) => notice.info(`Usunięto użytkownika ${u.username}.`),
  });

  function toggleAdmin(user) {
    const verb = user.is_admin ? "Odebrać" : "Nadać";
    if (window.confirm(`${verb} uprawnienia administratora: ${user.username}?`)) setRole.mutate(user);
  }

  function removeUser(user) {
    if (window.confirm(`Usunąć użytkownika ${user.username}? Tej operacji nie można cofnąć.`)) remove.mutate(user);
  }

  return (
    <>
      <ErrorMessage error={error} />
      <Notice notice={notice.notice} />
      <ul className="list admin-users">
        {users.map((u) => (
          <li key={u.id} className="admin-user">
            <div className="admin-user-row">
              <span className="admin-user-name">
                <strong>{u.username}</strong>
                {u.id === me.id && <span className="muted"> (Ty)</span>}
                <span className={`role-badge ${u.is_admin ? "admin" : ""}`}>
                  {u.is_admin ? "Administrator" : "Zwykły użytkownik"}
                </span>
              </span>
              <span className="admin-buttons">
                {u.id !== me.id && (
                  <button className="btn small" onClick={() => toggleAdmin(u)}>
                    {u.is_admin ? "Odbierz admina" : "Nadaj admina"}
                  </button>
                )}
                <button className="btn small" onClick={() => setPasswordFor(passwordFor === u.id ? null : u.id)}>
                  Zmień hasło
                </button>
                {u.id !== me.id && (
                  <button className="btn small danger" onClick={() => removeUser(u)}>
                    Usuń
                  </button>
                )}
              </span>
            </div>
            {passwordFor === u.id && (
              <SetPassword
                user={u}
                onCancel={() => setPasswordFor(null)}
                onDone={(msg) => {
                  setPasswordFor(null);
                  notice.info(msg);
                }}
              />
            )}
          </li>
        ))}
      </ul>
      <NewUserForm onAdded={notice.info} onError={notice.error} />
    </>
  );
}
