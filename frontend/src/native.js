// Integracja z aplikacją na Androida (Capacitor). W przeglądarce wszystko tu jest wyłączone.
import { Capacitor } from "@capacitor/core";
import { LocalNotifications } from "@capacitor/local-notifications";

export const isNativeApp = Capacitor.isNativePlatform();

let syncing = null;
let again = false;

/**
 * Pobiera z serwera plan powiadomień i podmienia nim wszystkie zaplanowane
 * powiadomienia systemowe na telefonie. Wywoływane po starcie, po każdej zmianie
 * danych (SSE) i po powrocie do aplikacji.
 */
export function syncNotifications() {
  if (!isNativeApp) return Promise.resolve();
  if (syncing) {
    again = true; // zmiana w trakcie synchronizacji — powtórz po zakończeniu
    return syncing;
  }
  syncing = doSync()
    .catch((e) => console.warn("Powiadomienia:", e))
    .finally(() => {
      syncing = null;
      if (again) {
        again = false;
        syncNotifications();
      }
    });
  return syncing;
}

async function doSync() {
  let { display } = await LocalNotifications.checkPermissions();
  if (display === "prompt" || display === "prompt-with-rationale") {
    ({ display } = await LocalNotifications.requestPermissions());
  }
  if (display !== "granted") return;

  const res = await fetch("/api/notifications");
  if (!res.ok) return;
  const plan = await res.json();

  const { notifications: pending } = await LocalNotifications.getPending();
  if (pending.length) {
    await LocalNotifications.cancel({ notifications: pending.map((n) => ({ id: n.id })) });
  }
  if (plan.length) {
    await LocalNotifications.schedule({
      notifications: plan.map((n) => ({
        id: n.id,
        title: n.title,
        body: n.body,
        schedule: { at: new Date(n.at), allowWhileIdle: true },
      })),
    });
  }
}

/** Po wylogowaniu telefon nie powinien dalej przypominać o cudzych sprawach. */
export async function clearNotifications() {
  if (!isNativeApp) return;
  const { notifications: pending } = await LocalNotifications.getPending();
  if (pending.length) {
    await LocalNotifications.cancel({ notifications: pending.map((n) => ({ id: n.id })) });
  }
}
