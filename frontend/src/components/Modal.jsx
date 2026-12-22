/** Okno dialogowe z formularzem; kliknięcie w tło zamyka. */
export default function Modal({ title, onClose, onSubmit, children }) {
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form className="modal card" onSubmit={onSubmit} aria-label={title}>
        <h3>{title}</h3>
        {children}
      </form>
    </div>
  );
}
