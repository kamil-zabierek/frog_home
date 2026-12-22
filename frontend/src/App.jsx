import { useEffect, useRef, useState } from "react";
import AlertBar from "./components/AlertBar.jsx";
import Shopping from "./components/Shopping.jsx";
import Chores from "./components/Chores.jsx";
import CalendarView from "./components/CalendarView.jsx";
import Login from "./components/Login.jsx";
import PasswordForm from "./components/PasswordForm.jsx";
import UsernameForm from "./components/UsernameForm.jsx";
import AdminPanel from "./components/AdminPanel.jsx";
import Weather from "./components/Weather.jsx";
import Recipes from "./components/Recipes.jsx";
import { api } from "./api.js";
import { CHANGED_EVENT, useLiveUpdates } from "./useLiveUpdates.js";
import { clearNotifications, isNativeApp, syncNotifications } from "./native.js";

const ALL_TABS = [
  { key: "pogoda", label: "Pogoda", icon: "🌤️", web: true },
  { key: "kalendarz", label: "Kalendarz", icon: "📅" },
  { key: "zakupy", label: "Zakupy", icon: "🛒" },
  { key: "przepisy", label: "Przepisy", icon: "📖" },
  { key: "czynnosci", label: "Czynności", icon: "🧹" },
];
// W aplikacji na telefon bez zakładki Pogoda.
const TABS = ALL_TABS.filter((t) => !(isNativeApp && t.web));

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
  return <Home user={user} onUserChange={setUser} />;
}

function UserMenu({ user, onUserChange }) {
  const [open, setOpen] = useState(false);
  // null | "username" | "password" | "settings"
  const [dialog, setDialog] = useState(null);
  const close = () => setDialog(null);

  function show(name) {
    setOpen(false);
    setDialog(name);
  }

  async function logout() {
    await api.post("/auth/logout").catch(() => {});
    await clearNotifications().catch(() => {});
    onUserChange(null);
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
      {dialog === "username" && <UsernameForm user={user} onSaved={onUserChange} onClose={close} />}
      {dialog === "password" && <PasswordForm onClose={close} />}
      {dialog === "settings" && <AdminPanel me={user} onClose={close} />}
    </div>
  );
}

function Home({ user, onUserChange }) {
  const [tab, setTab] = useState(initialTab);
  // Zwiększane po każdej zmianie czynności, żeby lista i belka alertów odświeżyły się razem.
  const [choresVersion, setChoresVersion] = useState(0);
  const bumpChores = () => setChoresVersion((v) => v + 1);
  // Zmiany innych użytkowników pojawiają się od razu, bez odświeżania strony.
  useLiveUpdates();

  // Aplikacja na telefon: powiadomienia systemowe zgodne z bieżącymi danymi.
  useEffect(() => {
    if (!isNativeApp) return;
    syncNotifications();
    const onVisible = () => document.visibilityState === "visible" && syncNotifications();
    window.addEventListener(CHANGED_EVENT, syncNotifications);
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.removeEventListener(CHANGED_EVENT, syncNotifications);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, []);

  useEffect(() => {
    window.history.replaceState(null, "", `#${tab}`);
  }, [tab]);

  // Alerty + pasek „Frog Home” są przypięte u góry; ich wysokość (--top-h) mówi
  // kolejnym przypiętym elementom (np. pasek kalendarza), gdzie mają stanąć.
  const topRef = useRef(null);
  useEffect(() => {
    const el = topRef.current;
    const root = document.documentElement.style;
    const ro = new ResizeObserver(() => root.setProperty("--top-h", `${el.offsetHeight}px`));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  return (
    <div className="app">
      <div className="sticky-top" ref={topRef}>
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
          <UserMenu user={user} onUserChange={onUserChange} />
        </header>
      </div>
      <main className="content">
        {tab === "zakupy" && <Shopping />}
        {tab === "czynnosci" && <Chores version={choresVersion} onChange={bumpChores} />}
        {tab === "przepisy" && <Recipes />}
        {tab === "pogoda" && !isNativeApp && <Weather user={user} />}
        {tab === "kalendarz" && <CalendarView onOpenChores={() => setTab("czynnosci")} onChange={bumpChores} />}
      </main>
    </div>
  );
}
