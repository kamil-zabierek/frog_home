// Integracja z aplikacją na Androida (Capacitor). W przeglądarce wszystko tu jest wyłączone.
import { Capacitor } from "@capacitor/core";
import { LocalNotifications } from "@capacitor/local-notifications";

export const isNativeApp = Capacitor.isNativePlatform();

async function cancelPending() {
  const { notifications: pending } = await LocalNotifications.getPending();
  if (pending.length) {
    await LocalNotifications.cancel({ notifications: pending.map((n) => ({ id: n.id })) });
  }
}

async function ensurePermission() {
  let { display } = await LocalNotifications.checkPermissions();
  if (display === "prompt" || display === "prompt-with-rationale") {
    ({ display } = await LocalNotifications.requestPermissions());
  }
  return display === "granted";
}

/** Podmienia wszystkie zaplanowane powiadomienia systemowe na plan z serwera. */
export async function schedulePlan(plan) {
  if (!isNativeApp || !(await ensurePermission())) return;
  await cancelPending();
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
  if (isNativeApp) await cancelPending();
}
