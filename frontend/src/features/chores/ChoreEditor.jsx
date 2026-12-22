import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import ChoreFields from "./ChoreFields.jsx";
import { choreChanges, formFromChore } from "./chores.js";

/** Edycja czynności pod jej wierszem: zmiany trafiają do serwera dopiero po „Zapisz”. */
export default function ChoreEditor({ chore, onClose }) {
  const [form, setForm] = useState(() => formFromChore(chore));
  const changes = choreChanges(chore, form);
  const dirty = Object.keys(changes).length > 0;
  const save = useApiMutation(() => api.patch(`/chores/${chore.id}`, changes), {
    inlineError: true,
    onSuccess: onClose,
  });

  function submit(e) {
    e.preventDefault();
    if (dirty && form.name.trim()) save.mutate();
  }

  return (
    <form className="chore-settings" onSubmit={submit}>
      <ChoreFields form={form} onChange={setForm} />
      <ErrorMessage error={save.error} />
      <div className="chore-settings-actions">
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={save.isPending || !dirty || !form.name.trim()}>
          Zapisz
        </button>
      </div>
    </form>
  );
}
