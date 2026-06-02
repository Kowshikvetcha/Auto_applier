/**
 * Match score meter — shows a radial/circular score indicator.
 */

interface MatchScoreProps {
  score: number | null;
  size?: number;
  showLabel?: boolean;
}

export function MatchScore({ score, size = 44, showLabel = true }: MatchScoreProps) {
  if (score === null) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <div style={{
          width: size,
          height: size,
          borderRadius: '50%',
          background: 'var(--surface-2)',
          border: '2px solid var(--border)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: '0.6875rem',
          color: 'var(--muted-2)',
        }}>—</div>
        {showLabel && <span style={{ fontSize: '0.8125rem', color: 'var(--muted)' }}>No score</span>}
      </div>
    );
  }

  const pct = Math.round(score * 100);
  const color = score >= 0.8 ? 'var(--success)' : score >= 0.62 ? 'var(--accent)' : 'var(--warning)';
  const radius = (size - 6) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDash = (score * circumference).toFixed(1);

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
      <div style={{ position: 'relative', width: size, height: size, flexShrink: 0 }}>
        <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
          <circle
            cx={size / 2} cy={size / 2} r={radius}
            fill="none"
            stroke="var(--border)"
            strokeWidth={3}
          />
          <circle
            cx={size / 2} cy={size / 2} r={radius}
            fill="none"
            stroke={color}
            strokeWidth={3}
            strokeLinecap="round"
            strokeDasharray={`${strokeDash} ${circumference}`}
            style={{ transition: 'stroke-dasharray 0.6s cubic-bezier(0.4,0,0.2,1)' }}
          />
        </svg>
        <span style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          fontSize: size < 50 ? '0.6875rem' : '0.875rem',
          fontWeight: 700,
          color,
        }}>
          {pct}
        </span>
      </div>
      {showLabel && (
        <span style={{ fontSize: '0.8125rem', color: 'var(--muted)', fontWeight: 500 }}>
          {pct >= 80 ? 'Excellent' : pct >= 70 ? 'Good' : pct >= 62 ? 'Fair' : 'Low'} match
        </span>
      )}
    </div>
  );
}
