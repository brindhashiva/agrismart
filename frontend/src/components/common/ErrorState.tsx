export interface ErrorStateProps {
  title: string;
  message: string;
  traceId?: string;
  onRetry?: () => void;
  retryLabel: string;
}

export function ErrorState({
  title,
  message,
  traceId,
  onRetry,
  retryLabel,
}: ErrorStateProps) {
  return (
    <div className="error-state" role="alert">
      <h3>{title}</h3>
      <p>{message}</p>
      {traceId && (
        <p className="state-meta">
          Reference: <code>{traceId}</code>
        </p>
      )}
      {onRetry && (
        <button type="button" className="button" onClick={onRetry}>
          {retryLabel}
        </button>
      )}
    </div>
  );
}
