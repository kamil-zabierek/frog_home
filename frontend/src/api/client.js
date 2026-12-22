import { liveVersions } from "./liveVersions.js";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** Treść błędu FastAPI → komunikat dla użytkownika. */
export function errorMessage(detail, fallback) {
  if (typeof detail === "string") return detail;
  // Błędy walidacji: lista {msg} — pokazujemy same komunikaty.
  if (Array.isArray(detail)) return detail.map((d) => String(d.msg).replace(/^Value error, /, "")).join("; ");
  return fallback;
}

async function request(method, url, body) {
  let res;
  try {
    res = await fetch(`/api${url}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Brak połączenia z serwerem");
  }
  const version = res.headers.get("X-Live-Version");
  if (version) liveVersions.markOwn(Number(version));
  if (!res.ok) {
    let detail;
    try {
      detail = (await res.json()).detail;
    } catch {
      /* odpowiedź bez JSON-a */
    }
    const fallback = res.status >= 500 ? `Serwer chwilowo nie odpowiada (${res.status})` : `Błąd ${res.status}`;
    throw new ApiError(res.status, errorMessage(detail, fallback));
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  get: (url) => request("GET", url),
  post: (url, body) => request("POST", url, body),
  patch: (url, body) => request("PATCH", url, body),
  put: (url, body) => request("PUT", url, body),
  del: (url) => request("DELETE", url),
};
