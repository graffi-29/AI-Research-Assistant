export default function LoadingState({
  label = "Loading research data...",
}) {
  return (
    <div className="loading-state">
      <div className="loading-spinner" />

      <div>
        <strong>{label}</strong>
        <span>
          Please wait a moment.
        </span>
      </div>
    </div>
  );
}

export function SkeletonCards({
  count = 3,
}) {
  return (
    <div className="skeleton-list">
      {Array.from(
        { length: count },
        (_, index) => (
          <div
            className="skeleton-card"
            key={index}
          >
            <div className="skeleton skeleton-icon" />

            <div className="skeleton-lines">
              <div className="skeleton skeleton-title" />
              <div className="skeleton skeleton-line" />
              <div className="skeleton skeleton-line short" />
            </div>
          </div>
        )
      )}
    </div>
  );
}