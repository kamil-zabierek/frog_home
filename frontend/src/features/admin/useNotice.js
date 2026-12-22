import { useState } from "react";

/** Komunikat „zrobione” albo błąd ostatniej akcji w panelu administratora. */
export function useNotice() {
  const [notice, setNotice] = useState(null); // { kind: "info" | "error", text }
  return {
    notice,
    info: (text) => setNotice({ kind: "info", text }),
    error: (err) => setNotice({ kind: "error", text: err.message }),
  };
}
