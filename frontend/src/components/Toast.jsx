import {
  CheckCircle2,
  CircleAlert,
  Info,
  X,
  XCircle,
} from "lucide-react";

const icons = {
  success: CheckCircle2,
  error: XCircle,
  warning: CircleAlert,
  info: Info,
};

export default function Toast({
  message,
  type = "info",
  onClose,
}) {
  if (!message) {
    return null;
  }

  const Icon =
    icons[type] || icons.info;

  return (
    <div
      className={`toast toast-${type}`}
      role="alert"
    >
      <Icon size={18} />

      <span>{message}</span>

      <button
        onClick={onClose}
        aria-label="Close notification"
      >
        <X size={15} />
      </button>
    </div>
  );
}