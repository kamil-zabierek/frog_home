import { useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../usePolling.js";

/** Ciemny lub biały tekst — zależnie od jasności tła (np. żółty „Razem” potrzebuje ciemnego). */
function textColor(hex) {
  const n = parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  return 0.299 * r + 0.587 * g + 0.114 * b > 160 ? "#1d2b22" : "#fff";
}

// Belka u góry: czerwone alerty czynności (zamyka „Wykonano”)
// i przypomnienia w kolorze kategorii (zamyka „OK”).
export default function AlertBar({ version, onChange }) {
  const { data: alerts, reload } = usePolling("/alerts", version);
  const { data: reminders, reload: reloadReminders } = usePolling("/reminders", version);
  const [busy, setBusy] = useState(null);

  if (!alerts?.length && !reminders?.length) return null;

  async function markDone(choreId) {
    setBusy(`alert-${choreId}`);
    try {
      await api.post(`/chores/${choreId}/done`);
      await Promise.all([reload(), reloadReminders()]);
      onChange();
    } finally {
      setBusy(null);
    }
  }

  async function dismiss(r) {
    setBusy(`${r.kind}-${r.id}`);
    try {
      await api.post(`/reminders/${r.kind}/${r.id}/dismiss`);
      await reloadReminders();
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="alerts" role="alert">
      {(alerts ?? []).map((a) => (
        <div key={`alert-${a.chore_id}`} className="alert alert-danger">
          <div className="alert-inner">
            <div className="alert-text">
              <div className="alert-title">{a.title}</div>
              <div className="alert-subtitle">{a.subtitle}</div>
            </div>
            <button
              className="alert-btn"
              disabled={busy === `alert-${a.chore_id}`}
              onClick={() => markDone(a.chore_id)}
            >
              Wykonano
            </button>
          </div>
        </div>
      ))}
      {(reminders ?? []).map((r) => (
        <div
          key={`${r.kind}-${r.id}`}
          className="alert alert-reminder"
          style={{ background: r.color, color: textColor(r.color) }}
        >
          <div className="alert-inner">
            <div className="alert-text">
              <div className="alert-title">🔔 {r.title}</div>
              <div className="alert-subtitle">{r.subtitle}</div>
            </div>
            <button
              className="alert-btn"
              style={{ color: textColor(r.color) === "#fff" ? r.color : "#1d2b22" }}
              disabled={busy === `${r.kind}-${r.id}`}
              onClick={() => dismiss(r)}
            >
              OK
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
