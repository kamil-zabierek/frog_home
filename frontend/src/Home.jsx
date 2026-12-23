import { useEffect, useRef, useState } from "react";
import { useLiveUpdates } from "./api/useLiveUpdates.js";
import AlertBar from "./components/AlertBar.jsx";
import UserMenu from "./features/account/UserMenu.jsx";
import CalendarView from "./features/calendar/CalendarView.jsx";
import Chores from "./features/chores/Chores.jsx";
import Recipes from "./features/recipes/Recipes.jsx";
import Shopping from "./features/shopping/Shopping.jsx";
import Today from "./features/today/Today.jsx";
import Weather from "./features/weather/Weather.jsx";
import NativeNotifications from "./native/NativeNotifications.jsx";
import { isNativeApp } from "./native/notifications.js";

const ALL_TABS = [
  { key: "dzis", label: "Dziś", icon: "🏠" },
  { key: "pogoda", label: "Pogoda", icon: "🌤️", webOnly: true },
  { key: "kalendarz", label: "Kalendarz", icon: "📅" },
  { key: "zakupy", label: "Zakupy", icon: "🛒" },
  { key: "przepisy", label: "Przepisy", icon: "📖" },
  { key: "czynnosci", label: "Czynności", icon: "🧹" },
];
// W aplikacji na telefon bez zakładki Pogoda.
const TABS = ALL_TABS.filter((t) => !(isNativeApp && t.webOnly));

function initialTab() {
  const hash = window.location.hash.slice(1);
  return TABS.some((t) => t.key === hash) ? hash : "dzis";
}

/** Wysokość przypiętej góry strony jako --top-h: kolejne przypięte elementy (np. pasek kalendarza) stają pod nią. */
function useTopHeight() {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    const ro = new ResizeObserver(() => document.documentElement.style.setProperty("--top-h", `${el.offsetHeight}px`));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return ref;
}

export default function Home({ user }) {
  const [tab, setTab] = useState(initialTab);
  const topRef = useTopHeight();
  // Zmiany innych użytkowników pojawiają się od razu, bez odświeżania strony.
  useLiveUpdates();

  useEffect(() => {
    window.history.replaceState(null, "", `#${tab}`);
  }, [tab]);

  return (
    <div className="app">
      {isNativeApp && <NativeNotifications />}
      <div className="sticky-top" ref={topRef}>
        <AlertBar />
        <header className="topbar">
          <img src="/frog.svg" alt="" className="logo" />
          <h1>Frog Home</h1>
          <nav className="tabs">
            {TABS.map((t) => (
              <button key={t.key} className={`tab ${tab === t.key ? "active" : ""}`} onClick={() => setTab(t.key)}>
                <span className="tab-icon">{t.icon}</span>
                <span className="tab-label">{t.label}</span>
              </button>
            ))}
          </nav>
          <UserMenu user={user} />
        </header>
      </div>
      <main className="content">
        {tab === "dzis" && (
          <Today onOpenCalendar={() => setTab("kalendarz")} onOpenChores={() => setTab("czynnosci")} />
        )}
        {tab === "zakupy" && <Shopping />}
        {tab === "czynnosci" && <Chores />}
        {tab === "przepisy" && <Recipes />}
        {tab === "pogoda" && <Weather user={user} />}
        {tab === "kalendarz" && <CalendarView onOpenChores={() => setTab("czynnosci")} />}
      </main>
    </div>
  );
}
