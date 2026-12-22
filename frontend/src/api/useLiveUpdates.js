import { useEffect } from "react";
import { liveVersions } from "./liveVersions.js";
import { refreshData } from "./queryClient.js";

const RETRY_MS = 5000;
const DEBOUNCE_MS = 150;
// Serwer wysyła „ping” co 25 s; po dłuższej ciszy uznajemy połączenie za martwe
// (np. proxy nie zamknęło go po restarcie backendu) i łączymy się od nowa.
const STALE_MS = 60_000;

/**
 * Nasłuchuje zmian na serwerze (SSE, /api/live). Gdy ktoś inny coś zmieni,
 * od razu odświeża widoczne dane. Własne zmiany karta odświeża sama (po mutacji).
 */
export function useLiveUpdates() {
  useEffect(() => {
    let source = null;
    let retryTimer = null;
    let debounceTimer = null;
    let pendingVersion = 0;
    let hadError = false;
    let stopped = false;
    let lastSeen = Date.now();
    const seen = () => {
      lastSeen = Date.now();
    };

    const onChange = (version) => {
      pendingVersion = Math.max(pendingVersion, version);
      clearTimeout(debounceTimer);
      // Sprawdzamy dopiero po chwili: odpowiedź na własną zmianę mogła przyjść po zdarzeniu.
      debounceTimer = setTimeout(() => {
        if (liveVersions.consume(pendingVersion)) refreshData();
        pendingVersion = 0;
      }, DEBOUNCE_MS);
    };

    const connect = () => {
      source?.close();
      seen();
      const es = new EventSource("/api/live");
      source = es;
      es.addEventListener("ping", seen);
      es.addEventListener("hello", (e) => {
        seen();
        liveVersions.reset(Number(e.data));
        // Po ponownym połączeniu mogliśmy przegapić zmiany: odświeżamy raz.
        if (hadError) refreshData();
        hadError = false;
      });
      es.addEventListener("change", (e) => {
        seen();
        onChange(Number(e.data));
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
