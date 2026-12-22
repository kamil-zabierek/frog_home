import { useEffect, useRef } from "react";

/**
 * Okno dialogowe na natywnym <dialog>: Escape i kliknięcie w tło zamykają, fokus zostaje w oknie.
 * Z `onSubmit` treść jest formularzem. Pole z `data-autofocus` dostaje fokus po otwarciu.
 */
export default function Modal({ title, onClose, onSubmit, closeButton = false, className = "", children }) {
  const ref = useRef(null);

  useEffect(() => {
    const dialog = ref.current;
    dialog.showModal?.();
    (dialog.querySelector("[data-autofocus]") ?? dialog).focus();
    return () => dialog.close?.();
  }, []);

  const Body = onSubmit ? "form" : "div";
  return (
    <dialog
      ref={ref}
      className="modal-dialog"
      aria-label={title}
      tabIndex={-1}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      // Kliknięcie poza treścią trafia w sam <dialog> (tło).
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <Body className={`modal card ${className}`} onSubmit={onSubmit}>
        <div className="modal-head">
          <h3>{title}</h3>
          {closeButton && (
            <button type="button" className="icon-btn" onClick={onClose} aria-label="Zamknij">
              ✕
            </button>
          )}
        </div>
        {children}
      </Body>
    </dialog>
  );
}
