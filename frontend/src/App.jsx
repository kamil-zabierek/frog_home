import { useEffect, useState } from "react";
import AlertBar from "./components/AlertBar.jsx";
import Shopping from "./components/Shopping.jsx";
import Chores from "./components/Chores.jsx";
import CalendarView from "./components/CalendarView.jsx";

const TABS = [
  { key: "zakupy", label: "Zakupy", icon: "🛒" },
  { key: "czynnosci", label: "Czynności", icon: "🧹" },
  { key: "kalendarz", label: "Kalendarz", icon: "📅" },
];

function initialTab() {
  const hash = window.location.hash.slice(1);
  return TABS.some((t) => t.key === hash) ? hash : "zakupy";
}

export default function App() {
  const [tab, setTab] = useState(initialTab);
  // Zwiększane po każdej zmianie czynności, żeby lista i belka alertów odświeżyły się razem.
  const [choresVersion, setChoresVersion] = useState(0);
  const bumpChores = () => setChoresVersion((v) => v + 1);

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
      </header>
      <main className="content">
        {tab === "zakupy" && <Shopping />}
        {tab === "czynnosci" && <Chores version={choresVersion} onChange={bumpChores} />}
        {tab === "kalendarz" && <CalendarView />}
      </main>
    </div>
  );
}
