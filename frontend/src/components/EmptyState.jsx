import {
  FileSearch,
  SearchX,
} from "lucide-react";

export default function EmptyState({
  icon: Icon = FileSearch,
  title,
  description,
  action,
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <Icon size={25} />
      </div>

      <h3>{title}</h3>

      <p>{description}</p>

      {action}
    </div>
  );
}