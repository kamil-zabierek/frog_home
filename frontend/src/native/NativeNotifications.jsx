import { useEffect } from "react";
import { useNotificationPlan } from "../api/queries.js";
import { isNativeApp, schedulePlan } from "./notifications.js";

// Kolejne synchronizacje idą jedna po drugiej (plan może się zmienić w trakcie poprzedniej).
let queue = Promise.resolve();

/**
 * Aplikacja na telefon: powiadomienia systemowe zgodne z bieżącymi danymi.
 * Plan jest zwykłym zapytaniem, więc odświeża się po każdej zmianie danych, tak jak reszta ekranu.
 */
export default function NativeNotifications() {
  const { data: plan } = useNotificationPlan(isNativeApp);

  useEffect(() => {
    if (!plan) return;
    queue = queue.then(() => schedulePlan(plan)).catch((e) => console.warn("Powiadomienia:", e));
  }, [plan]);

  return null;
}
