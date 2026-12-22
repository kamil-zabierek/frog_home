import { useCallback, useEffect, useState } from "react";
import { notifyUnauthorized } from "./api.js";
import { CHANGED_EVENT } from "./useLiveUpdates.js";

// Zapas na wypadek zerwanego połączenia SSE; na co dzień dane odświeża useLiveUpdates.
const POLL_MS = 60000;

/**
 * Pobiera dane z API i odświeża je: od razu po zmianie u kogokolwiek (SSE),
 * po powrocie do karty, gdy zmieni się `version`, oraz awaryjnie co minutę.
 */
export function usePolling(url, version) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    try {
      const res = await fetch(`/api${url}`);
      if (res.status === 401) {
        notifyUnauthorized();
        return;
      }
      if (!res.ok) throw new Error(res.statusText);
      setData(await res.json());
      setError(null);
    } catch (e) {
      setError(e.message || "Błąd połączenia");
    }
  }, [url]);

  useEffect(() => {
    load();
    const id = setInterval(load, POLL_MS);
    const onVisible = () => document.visibilityState === "visible" && load();
    document.addEventListener("visibilitychange", onVisible);
    window.addEventListener(CHANGED_EVENT, load);
    return () => {
      clearInterval(id);
      document.removeEventListener("visibilitychange", onVisible);
      window.removeEventListener(CHANGED_EVENT, load);
    };
  }, [load, version]);

  return { data, error, reload: load };
}
