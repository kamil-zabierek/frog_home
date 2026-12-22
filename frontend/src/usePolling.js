import { useCallback, useEffect, useState } from "react";

const POLL_MS = 15000;

/** Pobiera dane z API, odświeża co 15 s, po powrocie do karty i gdy zmieni się `version`. */
export function usePolling(url, version) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(async () => {
    try {
      const res = await fetch(`/api${url}`);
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
    return () => {
      clearInterval(id);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [load, version]);

  return { data, error, reload: load };
}
