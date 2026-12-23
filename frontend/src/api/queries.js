// Zapytania i zmiany danych (TanStack Query). Klucz zapytania = ścieżka API.
import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { api } from "./client.js";
import { ME_KEY, STATIC } from "./queryClient.js";

const fetchPath = ({ queryKey }) => api.get(queryKey.join(""));
const useApiQuery = (path, options) => useQuery({ queryKey: [path], queryFn: fetchPath, ...options });

// ---------- Konto ----------

export function useMe() {
  return useQuery({
    queryKey: ME_KEY,
    // null = niezalogowany (także gdy serwer nie odpowiada — logowanie pokaże błąd).
    queryFn: () => api.get("/auth/me").catch(() => null),
    ...STATIC,
  });
}

// ---------- Słowniki (app/data/*.json) ----------

export const useIntervals = () => useApiQuery("/intervals", STATIC);
export const usePeople = () => useApiQuery("/calendar/people", STATIC);
export const useReminderOptions = () => useApiQuery("/reminder-options", STATIC);
export const useRecurrences = () => useApiQuery("/calendar/recurrences", STATIC);

// ---------- Dane ----------

export const useShoppingCategories = () => useApiQuery("/categories");
export const useShopping = () => useApiQuery("/shopping");
export const useProducts = () => useApiQuery("/products");
export const useChores = () => useApiQuery("/chores");
export const useAlerts = () => useApiQuery("/alerts");
export const useReminders = () => useApiQuery("/reminders");
export const useRecipes = () => useApiQuery("/recipes");
export const useRecipeCategories = () => useApiQuery("/recipe-categories");
export const useWeather = () => useApiQuery("/weather");
/** Wszystkie wydarzenia, każde raz (cykliczne z najbliższym wystąpieniem). */
export const useEventList = () => useApiQuery("/events/list");
/** Święta i imieniny w danym dniu ("RRRR-MM-DD"). */
export const useDayInfo = (day) => useApiQuery(`/day-info?day=${day}`);
export const useAdminUsers = () => useApiQuery("/admin/users");
export const useAdminProducts = () => useApiQuery("/admin/products");

/** Wydarzenia z przedziału dat; przy zmianie przedziału widać poprzednie, dopóki nie przyjdą nowe. */
export const useEvents = (start, end) =>
  useApiQuery(`/events?start=${start}&end=${end}`, { placeholderData: keepPreviousData });

/** Wyszukiwanie miejscowości (pogoda); `term` null = jeszcze nie szukano. */
export const useLocationSearch = (term) =>
  useApiQuery(`/weather/search?q=${encodeURIComponent(term ?? "")}`, { ...STATIC, enabled: Boolean(term) });

export const useNotificationPlan = (enabled) => useApiQuery("/notifications", { enabled });

// ---------- Zmiany ----------

/**
 * Zmiana danych na serwerze. Po sukcesie odświeża się wszystko, co widać (queryClient.js);
 * błąd trafia do komunikatu, chyba że formularz pokazuje go sam (`inlineError: true`).
 */
export function useApiMutation(mutationFn, { inlineError = false, ...options } = {}) {
  return useMutation({ mutationFn, meta: { inlineError }, ...options });
}
