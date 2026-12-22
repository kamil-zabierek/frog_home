import { MutationCache, QueryCache, QueryClient } from "@tanstack/react-query";
import { showToast } from "../components/toast.js";

export const ME_KEY = ["me"];
// Zapas na wypadek zerwanego połączenia SSE; na co dzień dane odświeża useLiveUpdates.
const FALLBACK_REFRESH_MS = 60_000;

/** Sesja wygasła — App pokazuje ekran logowania. */
function handleUnauthorized(error) {
  if (error?.status === 401) queryClient.setQueryData(ME_KEY, null);
}

export const queryClient = new QueryClient({
  queryCache: new QueryCache({ onError: handleUnauthorized }),
  mutationCache: new MutationCache({
    // Po każdej zmianie odświeżamy wszystko, co jest na ekranie: zmiana czynności dotyczy
    // też alertów, przypomnień i kalendarza. Zwrócona obietnica: mutateAsync czeka na świeże dane.
    onSuccess: () => refreshData(),
    onError: (error, _variables, _context, mutation) => {
      handleUnauthorized(error);
      // Formularze pokazują błąd u siebie (meta.inlineError); pozostałe akcje — w komunikacie.
      if (error?.status !== 401 && !mutation.meta?.inlineError) showToast(error.message);
    },
  }),
  defaultOptions: {
    queries: {
      refetchInterval: FALLBACK_REFRESH_MS,
      retry: 1,
    },
  },
});

/** Słowniki z app/data/*.json — nie zmieniają się w trakcie działania aplikacji. */
export const STATIC = { staleTime: Infinity, refetchInterval: false, meta: { static: true } };

/** Pobiera od nowa wszystkie widoczne dane (poza słownikami). */
export function refreshData() {
  return queryClient.invalidateQueries({ predicate: (query) => !query.meta?.static });
}
