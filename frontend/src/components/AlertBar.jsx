import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";

// Czerwona belka u góry. Zamyka się tylko przyciskiem „Wykonano”.
export default function AlertBar({ version, onChange }) {
  const { data: alerts, reload } = usePolling("/alerts", version);
  const [busy, setBusy] = useState(null);

  if (!alerts?.length) return null;

  async function markDone(choreId) {
    setBusy(choreId);
    try {
      await api.post(`/chores/${choreId}/done`);
      await reload();
      onChange();
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="alerts" role="alert">
      {alerts.map((a) => (
        <div key={a.chore_id} className="alert">
          <div className="alert-text">
            <div className="alert-title">{a.title}</div>
            <div className="alert-subtitle">{a.subtitle}</div>
          </div>
          <button
            className="alert-btn"
            disabled={busy === a.chore_id}
            onClick={() => markDone(a.chore_id)}
          >
            Wykonano
          </button>
        </div>
      ))}
    </div>
  );
}
