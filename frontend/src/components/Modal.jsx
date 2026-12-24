import {
  AlertTriangle,
  X,
} from "lucide-react";

export default function Modal({
  open,
  title,
  description,
  confirmText = "Confirm",
  cancelText = "Cancel",
  onConfirm,
  onCancel,
  loading = false,
}) {
  if (!open) {
    return null;
  }

  return (
    <div
      className="modal-backdrop"
      onMouseDown={(event) => {
        if (
          event.target === event.currentTarget &&
          !loading
        ) {
          onCancel?.();
        }
      }}
    >
      <div className="modal">
        <button
          className="modal-close"
          onClick={onCancel}
          disabled={loading}
        >
          <X size={18} />
        </button>

        <div className="modal-icon">
          <AlertTriangle size={22} />
        </div>

        <h2>{title}</h2>

        <p>{description}</p>

        <div className="modal-actions">
          <button
            className="secondary-button"
            onClick={onCancel}
            disabled={loading}
          >
            {cancelText}
          </button>

          <button
            className="danger-button"
            onClick={onConfirm}
            disabled={loading}
          >
            {loading && (
              <span className="button-spinner" />
            )}

            {loading
              ? "Deleting..."
              : confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}