import { useEffect } from "react";

export const CHANGED_EVENT = "frog:changed";
const RETRY_MS = 5000;
const DEBOUNCE_MS = 150;
// Serwer wysyła „ping” co 25 s; po dłuższej ciszy uznajemy połączenie za martwe
// (np. proxy nie zamknęło go po restarcie backendu) i łączymy się od nowa.
const STALE_MS = 60000;

/**
 * Nasłuchuje powiadomień serwera (SSE, /api/live). Gdy ktokolwiek coś zmieni,
 * rozgłasza w oknie zdarzenie `frog:changed`, a usePolling od razu pobiera dane.
 */
export function useLiveUpdates() {
  useEffect(() => {
    let source = null;
    let retryTimer = null;
    let debounceTimer = null;
    let hadError = false;
    let stopped = false;
    let lastSeen = Date.now();
    const seen = () => {
      lastSeen = Date.now();
    };

    const notify = () => {
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(() => window.dispatchEvent(new Event(CHANGED_EVENT)), DEBOUNCE_MS);
    };

    const connect = () => {
      source?.close();
      seen();
      const es = new EventSource("/api/live");
      source = es;
      es.addEventListener("ping", seen);
      es.addEventListener("hello", () => {
        seen();
        // Po ponownym połączeniu mogliśmy przegapić zmiany: odświeżamy raz.
        if (hadError) notify();
        hadError = false;
      });
      es.addEventListener("change", () => {
        seen();
        notify();
      });
      es.onerror = () => {
        hadError = true;
        // Przeglądarka sama wznawia połączenie, chyba że serwer odpowiedział błędem
        // (np. 401 albo 502 przy restarcie) — wtedy próbujemy ponownie sami.
        if (es.readyState === EventSource.CLOSED && source === es && !stopped) {
          clearTimeout(retryTimer);
          retryTimer = setTimeout(connect, RETRY_MS);
        }
      };
    };

    connect();
    const watchdog = setInterval(() => {
      if (Date.now() - lastSeen > STALE_MS) {
        hadError = true;
        clearTimeout(retryTimer);
        connect();
      }
    }, STALE_MS / 4);
    return () => {
      stopped = true;
      clearInterval(watchdog);
      clearTimeout(retryTimer);
      clearTimeout(debounceTimer);
      source?.close();
    };
  }, []);
}
