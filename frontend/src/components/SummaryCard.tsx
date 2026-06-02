import { ReactNode } from 'react';

export interface SummaryCardProps {
  title: string;
  value: number | string;
  icon: ReactNode;
  variant?: 'default' | 'accent' | 'warning';
  onClick?: () => void;
  subtitle?: string;
}

const VARIANT_STYLES: Record<
  NonNullable<SummaryCardProps['variant']>,
  { iconBg: string; iconColor: string; valuColor: string; border: string }
> = {
  default: {
    iconBg: 'var(--surface-2)',
    iconColor: 'var(--muted)',
    valuColor: 'var(--text)',
    border: 'var(--border)',
  },
  accent: {
    iconBg: 'var(--accent-light)',
    iconColor: 'var(--accent)',
    valuColor: 'var(--accent)',
    border: 'rgba(15,118,110,0.2)',
  },
  warning: {
    iconBg: 'var(--warning-light)',
    iconColor: 'var(--warning)',
    valuColor: 'var(--warning)',
    border: 'rgba(184,121,27,0.2)',
  },
};

export function SummaryCard({ title, value, icon, variant = 'default', onClick, subtitle }: SummaryCardProps) {
  const vs = VARIANT_STYLES[variant];
  const isClickable = !!onClick;

  return (
    <div
      role={isClickable ? 'button' : undefined}
      tabIndex={isClickable ? 0 : undefined}
      onClick={onClick}
      onKeyDown={isClickable ? (e) => { if (e.key === 'Enter' || e.key === ' ') onClick?.(); } : undefined}
      style={{
        background: 'var(--surface)',
        border: `1.5px solid ${vs.border}`,
        borderRadius: 'var(--radius)',
        boxShadow: 'var(--shadow)',
        padding: '20px 24px',
        display: 'flex',
        alignItems: 'flex-start',
        gap: 16,
        cursor: isClickable ? 'pointer' : 'default',
        transition: 'var(--transition)',
        position: 'relative',
        overflow: 'hidden',
        userSelect: 'none',
      }}
      className={isClickable ? 'summary-card-clickable' : undefined}
    >
      {/* Subtle gradient accent for non-default variants */}
      {variant !== 'default' && (
        <div style={{
          position: 'absolute', top: 0, right: 0,
          width: 120, height: 120,
          background: variant === 'accent'
            ? 'radial-gradient(circle at top right, rgba(15,118,110,0.06), transparent)'
            : 'radial-gradient(circle at top right, rgba(184,121,27,0.06), transparent)',
          pointerEvents: 'none',
        }} />
      )}

      {/* Icon */}
      <div style={{
        width: 44, height: 44, flexShrink: 0,
        background: vs.iconBg,
        borderRadius: 'var(--radius-sm)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        color: vs.iconColor,
      }}>
        {icon}
      </div>

      {/* Content */}
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{
          fontSize: 'clamp(1.5rem, 3vw, 2rem)',
          fontFamily: 'var(--font-display)',
          fontWeight: 700,
          color: vs.valuColor,
          lineHeight: 1.1,
          letterSpacing: '-0.02em',
        }}>
          {typeof value === 'number' ? value.toLocaleString() : value}
        </div>
        <div style={{
          fontSize: '0.875rem', fontWeight: 600,
          color: 'var(--text-2)', marginTop: 3,
        }}>
          {title}
        </div>
        {subtitle && (
          <div style={{ fontSize: '0.75rem', color: 'var(--muted)', marginTop: 2 }}>
            {subtitle}
          </div>
        )}
      </div>

      {/* Chevron for clickable */}
      {isClickable && (
        <div style={{ color: 'var(--muted-2)', flexShrink: 0, alignSelf: 'center' }}>
          <svg width="16" height="16" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 18l6-6-6-6" />
          </svg>
        </div>
      )}

      <style>{`
        .summary-card-clickable:hover {
          box-shadow: var(--shadow-md) !important;
          transform: translateY(-1px);
        }
        .summary-card-clickable:active { transform: translateY(0); }
      `}</style>
    </div>
  );
}
