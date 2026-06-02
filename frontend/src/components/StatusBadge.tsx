/**
 * Status badge component — maps job/application status to visual badge.
 */

const STATUS_MAP: Record<string, { label: string; className: string; dot: string }> = {
  SOURCED:      { label: 'Sourced',       className: 'badge-muted',   dot: '#928c81' },
  RANKED:       { label: 'Ranked',        className: 'badge-info',    dot: '#1d5d9b' },
  FILTERED_OUT: { label: 'Filtered',      className: 'badge-muted',   dot: '#928c81' },
  TAILORED:     { label: 'Tailored',      className: 'badge-info',    dot: '#1d5d9b' },
  READY:        { label: 'Ready',         className: 'badge-info',    dot: '#1d5d9b' },
  SUBMITTING:   { label: 'Applying…',     className: 'badge-warning', dot: '#b8791b' },
  SUBMITTED:    { label: 'Applied',       className: 'badge-success', dot: '#2f7d4f' },
  NEEDS_REVIEW: { label: 'Needs Review',  className: 'badge-accent',  dot: '#0f766e' },
  FAILED:       { label: 'Failed',        className: 'badge-danger',  dot: '#b3401f' },
  SKIPPED:      { label: 'Skipped',       className: 'badge-muted',   dot: '#928c81' },
  PENDING:      { label: 'Pending',       className: 'badge-warning', dot: '#b8791b' },
  // Run statuses
  running:      { label: 'Running',       className: 'badge-warning', dot: '#b8791b' },
  completed:    { label: 'Completed',     className: 'badge-success', dot: '#2f7d4f' },
  failed:       { label: 'Failed',        className: 'badge-danger',  dot: '#b3401f' },
};

interface StatusBadgeProps {
  status: string;
  size?: 'sm' | 'md';
}

export function StatusBadge({ status, size = 'md' }: StatusBadgeProps) {
  const cfg = STATUS_MAP[status] || { label: status, className: 'badge-muted', dot: '#928c81' };
  return (
    <span
      className={`badge ${cfg.className}`}
      style={{ fontSize: size === 'sm' ? '0.7rem' : undefined }}
    >
      <span style={{
        width: 6,
        height: 6,
        borderRadius: '50%',
        background: cfg.dot,
        display: 'inline-block',
        flexShrink: 0,
      }} />
      {cfg.label}
    </span>
  );
}
