import { useEffect, useState } from "react";
import AlertBar from "./components/AlertBar.jsx";
import Shopping from "./components/Shopping.jsx";
import Chores from "./components/Chores.jsx";
import CalendarView from "./components/CalendarView.jsx";
import Login from "./components/Login.jsx";
import PasswordForm from "./components/PasswordForm.jsx";
import AdminPanel from "./components/AdminPanel.jsx";
import Weather from "./components/Weather.jsx";
import { api } from "./api.js";
import { useLiveUpdates } from "./useLiveUpdates.js";

const TABS = [
  { key: "kalendarz", label: "Kalendarz", icon: "📅" },
  { key: "zakupy", label: "Zakupy", icon: "🛒" },
  { key: "czynnosci", label: "Czynności", icon: "🧹" },
  { key: "pogoda", label: "Pogoda", icon: "🌤️" },
];

function initialTab() {
  const hash = window.location.hash.slice(1);
  return TABS.some((t) => t.key === hash) ? hash : "zakupy";
}

export default function App() {
  // undefined = sprawdzam sesję, null = niezalogowany.
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    api.get("/auth/me").then(setUser, () => setUser(null));
    const onUnauthorized = () => setUser(null);
    window.addEventListener("frog:unauthorized", onUnauthorized);
    return () => window.removeEventListener("frog:unauthorized", onUnauthorized);
  }, []);

  if (user === undefined) return null;
  if (user === null) return <Login onLogin={setUser} />;
  return <Home user={user} onLogout={() => setUser(null)} />;
}

function UserMenu({ user, onLogout }) {
  const [open, setOpen] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const [adminOpen, setAdminOpen] = useState(false);

  async function logout() {
    await api.post("/auth/logout").catch(() => {});
    onLogout();
  }

  return (
    <div className="user-menu">
      {user.is_admin && (
        <button
          className="admin-btn"
          onClick={() => setAdminOpen(true)}
          aria-label="Administracja"
          title="Administracja: użytkownicy"
        >
          ⚙️
        </button>
      )}
      <button className="user-btn" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        👤 <span className="user-name">{user.username}</span>
      </button>
      {open && (
        <div className="user-dropdown" onMouseLeave={() => setOpen(false)}>
          <button
            onClick={() => {
              setOpen(false);
              setChangingPassword(true);
            }}
          >
            Zmień hasło
          </button>
          <button onClick={logout}>Wyloguj</button>
        </div>
      )}
      {changingPassword && <PasswordForm onClose={() => setChangingPassword(false)} />}
      {adminOpen && <AdminPanel me={user} onClose={() => setAdminOpen(false)} />}
    </div>
  );
}

function Home({ user, onLogout }) {
  const [tab, setTab] = useState(initialTab);
  // Zwiększane po każdej zmianie czynności, żeby lista i belka alertów odświeżyły się razem.
  const [choresVersion, setChoresVersion] = useState(0);
  const bumpChores = () => setChoresVersion((v) => v + 1);
  // Zmiany innych użytkowników pojawiają się od razu, bez odświeżania strony.
  useLiveUpdates();

  useEffect(() => {
    window.history.replaceState(null, "", `#${tab}`);
  }, [tab]);

  return (
    <div className="app">
      <AlertBar version={choresVersion} onChange={bumpChores} />
      <header className="topbar">
        <img src="/frog.svg" alt="" className="logo" />
        <h1>Frog Home</h1>
        <nav className="tabs">
          {TABS.map((t) => (
            <button
              key={t.key}
              className={`tab ${tab === t.key ? "active" : ""}`}
              onClick={() => setTab(t.key)}
            >
              <span className="tab-icon">{t.icon}</span>
              <span className="tab-label">{t.label}</span>
            </button>
          ))}
        </nav>
        <UserMenu user={user} onLogout={onLogout} />
      </header>
      <main className="content">
        {tab === "zakupy" && <Shopping />}
        {tab === "czynnosci" && <Chores version={choresVersion} onChange={bumpChores} />}
        {tab === "pogoda" && <Weather user={user} />}
        {tab === "kalendarz" && <CalendarView onOpenChores={() => setTab("czynnosci")} onChange={bumpChores} />}
      </main>
    </div>
  );
}
