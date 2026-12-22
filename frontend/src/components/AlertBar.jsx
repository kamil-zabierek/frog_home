import { api } from "../api/client.js";
import { useAlerts, useApiMutation, useReminders } from "../api/queries.js";
import { textColor } from "../lib/colors.js";

// Belka u góry: czerwone alerty czynności (zamyka „Wykonano”)
// i przypomnienia w kolorze kategorii (zamyka „OK”).
export default function AlertBar() {
  const { data: alerts = [] } = useAlerts();
  const { data: reminders = [] } = useReminders();
  const markDone = useApiMutation((choreId) => api.post(`/chores/${choreId}/done`));
  const dismiss = useApiMutation((r) => api.post(`/reminders/${r.kind}/${r.id}/dismiss`));

  if (!alerts.length && !reminders.length) return null;

  const busy = (mutation, value) => mutation.isPending && mutation.variables === value;

  return (
    <div className="alerts" role="alert">
      {alerts.map((a) => (
        <div key={`alert-${a.chore_id}`} className="alert alert-danger">
          <div className="alert-inner">
            <div className="alert-text">
              <div className="alert-title">{a.title}</div>
              <div className="alert-subtitle">{a.subtitle}</div>
            </div>
            <button
              className="alert-btn"
              disabled={busy(markDone, a.chore_id)}
              onClick={() => markDone.mutate(a.chore_id)}
            >
              Wykonano
            </button>
          </div>
        </div>
      ))}
      {reminders.map((r) => {
        const fg = textColor(r.color);
        return (
          <div key={`${r.kind}-${r.id}`} className="alert alert-reminder" style={{ background: r.color, color: fg }}>
            <div className="alert-inner">
              <div className="alert-text">
                <div className="alert-title">🔔 {r.title}</div>
                <div className="alert-subtitle">{r.subtitle}</div>
              </div>
              <button
                className="alert-btn"
                style={{ color: fg === "#fff" ? r.color : "#1d2b22" }}
                disabled={busy(dismiss, r)}
                onClick={() => dismiss.mutate(r)}
              >
                OK
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
