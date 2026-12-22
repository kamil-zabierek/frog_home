/** Sesja wygasła lub wylogowano — App pokazuje wtedy ekran logowania. */
export function notifyUnauthorized() {
  window.dispatchEvent(new Event("frog:unauthorized"));
}

async function request(method, url, body) {
  const res = await fetch(`/api${url}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && !url.startsWith("/auth/")) notifyUnauthorized();
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") detail = data.detail;
      // Błędy walidacji FastAPI: lista {msg} — pokazujemy same komunikaty.
      else if (Array.isArray(data.detail))
        detail = data.detail.map((d) => String(d.msg).replace(/^Value error, /, "")).join("; ");
      else detail = JSON.stringify(data.detail);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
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
