import { X } from "lucide-react";

export default function InfoModal({
  open,
  title,
  children,
  onClose,
  actions,
}) {
  if (!open) {
    return null;
  }

  return (
    <div
      className="modal-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose?.();
        }
      }}
    >
      <div className="modal info-modal">
        <button
          className="modal-close"
          onClick={onClose}
          aria-label="Close dialog"
        >
          <X size={18} />
        </button>

        <h2>{title}</h2>
        <div className="info-modal-content">{children}</div>

        <div className="modal-actions">
          {actions || (
            <button
              className="secondary-button"
              onClick={onClose}
            >
              Close
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
