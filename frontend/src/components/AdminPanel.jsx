import { useEffect, useState } from "react";
import { api } from "../api.js";
import AdminProducts from "./AdminProducts.jsx";

/** Formularz nowego hasła dla wybranego użytkownika (zapis dopiero przyciskiem). */
function SetPassword({ user, onDone, onCancel }) {
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.post(`/admin/users/${user.id}/password`, { new_password: password });
      onDone(`Hasło użytkownika ${user.username} zmienione.`);
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="admin-password" onSubmit={submit}>
      <input
        className="input"
        type="password"
        placeholder="Nowe hasło (min. 6 znaków)"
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
      {error && <div className="error">{error}</div>}
      <div className="admin-actions">
        <button type="button" className="btn" onClick={onCancel}>
          Anuluj
        </button>
        <button className="btn primary" disabled={busy || password.length < 6 || password !== repeat}>
          Zapisz hasło
        </button>
      </div>
    </form>
  );
}

/** Panel administratora: użytkownicy (role, hasła, dodawanie, usuwanie) i baza produktów. */
export default function AdminPanel({ me, onClose }) {
  const [users, setUsers] = useState(null);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);
  const [passwordFor, setPasswordFor] = useState(null);
  const [newName, setNewName] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newAdmin, setNewAdmin] = useState(false);
  const [section, setSection] = useState("users");

  async function load() {
    try {
      setUsers(await api.get("/admin/users"));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function run(action, message) {
    setError(null);
    setInfo(null);
    try {
      await action();
      if (message) setInfo(message);
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  function toggleAdmin(user) {
    const verb = user.is_admin ? "Odebrać" : "Nadać";
    if (!window.confirm(`${verb} uprawnienia administratora: ${user.username}?`)) return;
    run(
      () => api.patch(`/admin/users/${user.id}`, { is_admin: !user.is_admin }),
      `${user.username}: ${user.is_admin ? "zwykły użytkownik" : "administrator"}.`
    );
  }

  function remove(user) {
    if (!window.confirm(`Usunąć użytkownika ${user.username}? Tej operacji nie można cofnąć.`)) return;
    run(() => api.del(`/admin/users/${user.id}`), `Usunięto użytkownika ${user.username}.`);
  }

  function add(e) {
    e.preventDefault();
    run(async () => {
      await api.post("/admin/users", { username: newName.trim(), password: newPassword, is_admin: newAdmin });
      setNewName("");
      setNewPassword("");
      setNewAdmin(false);
    }, `Dodano użytkownika ${newName.trim()}.`);
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal card admin-panel" role="dialog" aria-label="Administracja">
        <div className="admin-head">
          <h3>⚙️ Ustawienia</h3>
          <button className="icon-btn" onClick={onClose} aria-label="Zamknij">
            ✕
          </button>
        </div>
        <div className="segmented admin-sections" role="tablist">
          {[
            ["users", "Użytkownicy"],
            ["products", "Baza produktów"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={section === key}
              className={section === key ? "active" : ""}
              onClick={() => setSection(key)}
            >
              {label}
            </button>
          ))}
        </div>

        {section === "products" && <AdminProducts />}
        {section === "users" && (
          <>

            {error && <div className="error">{error}</div>}
            {info && <div className="info">{info}</div>}

            <ul className="list admin-users">
              {(users ?? []).map((u) => (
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
                        <button className="btn small danger" onClick={() => remove(u)}>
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
                        setError(null);
                        setInfo(msg);
                      }}
                    />
                  )}
                </li>
              ))}
            </ul>

            <form className="admin-add" onSubmit={add}>
              <h4>Dodaj użytkownika</h4>
              <div className="field-row">
                <label className="field">
                  <span>Login</span>
                  <input className="input" value={newName} onChange={(e) => setNewName(e.target.value)} maxLength={60} />
                </label>
                <label className="field">
                  <span>Hasło (min. 6 znaków)</span>
                  <input
                    className="input"
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    autoComplete="new-password"
                  />
                </label>
              </div>
              <div className="admin-actions">
                <label className="check">
                  <input type="checkbox" checked={newAdmin} onChange={(e) => setNewAdmin(e.target.checked)} />
                  Administrator
                </label>
                <span className="spacer" />
                <button className="btn primary" disabled={!newName.trim() || newPassword.length < 6}>
                  Dodaj
                </button>
              </div>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
