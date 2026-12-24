export default function StatCard({
  icon: Icon,
  label,
  value,
  description,
  accent = "blue",
}) {
  return (
    <div
      className={`stat-card stat-card-${accent}`}
    >
      <div className="stat-card-top">
        <div className="stat-icon">
          <Icon size={19} />
        </div>

        <span className="stat-live">
          Live
        </span>
      </div>

      <div className="stat-value">
        {value}
      </div>

      <div className="stat-label">
        {label}
      </div>

      {description && (
        <div className="stat-description">
          {description}
        </div>
      )}
    </div>
  );
}