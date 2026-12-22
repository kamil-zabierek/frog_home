import { useState } from "react";
import { api } from "../../api/client.js";
import { ME_KEY, queryClient } from "../../api/queryClient.js";
import { clearNotifications } from "../../native/notifications.js";
import AdminPanel from "../admin/AdminPanel.jsx";
import PasswordForm from "./PasswordForm.jsx";
import UsernameForm from "./UsernameForm.jsx";

async function logout() {
  await api.post("/auth/logout").catch(() => {});
  await clearNotifications().catch(() => {});
  queryClient.clear();
  queryClient.setQueryData(ME_KEY, null);
}

export default function UserMenu({ user }) {
  const [open, setOpen] = useState(false);
  // null | "username" | "password" | "settings"
  const [dialog, setDialog] = useState(null);
  const close = () => setDialog(null);

  function show(name) {
    setOpen(false);
    setDialog(name);
  }

  return (
    <div className="user-menu">
      {user.is_admin && (
        <button
          className="admin-btn"
          onClick={() => show("settings")}
          aria-label="Administracja"
          title="Ustawienia: użytkownicy i baza produktów"
        >
          ⚙️
        </button>
      )}
      <button className="user-btn" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        👤 <span className="user-name">{user.username}</span>
      </button>
      {open && (
        <div className="user-dropdown" onMouseLeave={() => setOpen(false)}>
          <button onClick={() => show("username")}>Zmień nazwę</button>
          <button onClick={() => show("password")}>Zmień hasło</button>
          <button onClick={logout}>Wyloguj</button>
        </div>
      )}
      {dialog === "username" && <UsernameForm user={user} onClose={close} />}
      {dialog === "password" && <PasswordForm onClose={close} />}
      {dialog === "settings" && <AdminPanel me={user} onClose={close} />}
    </div>
  );
}
