import { useState } from "react";
import { api } from "../../api/client.js";
import { useApiMutation } from "../../api/queries.js";
import ErrorMessage from "../../components/ErrorMessage.jsx";
import Modal from "../../components/Modal.jsx";
import ChoreFields from "./ChoreFields.jsx";
import { emptyForm, formToPayload } from "./chores.js";

/** Okno dodawania nowej czynności. */
export default function NewChoreDialog({ onClose }) {
  const [form, setForm] = useState(emptyForm);
  const add = useApiMutation(() => api.post("/chores", formToPayload(form)), {
    inlineError: true,
    onSuccess: onClose,
  });
  const valid = form.name.trim() && form.interval;

  function submit(e) {
    e.preventDefault();
    if (valid) add.mutate();
  }

  return (
    <Modal title="Nowa czynność" onClose={onClose} onSubmit={submit}>
      <ChoreFields form={form} onChange={setForm} isNew />
      <ErrorMessage error={add.error} />
      <div className="modal-actions">
        <span className="spacer" />
        <button type="button" className="btn" onClick={onClose}>
          Anuluj
        </button>
        <button className="btn primary" disabled={add.isPending || !valid}>
          Dodaj
        </button>
      </div>
    </Modal>
  );
}
