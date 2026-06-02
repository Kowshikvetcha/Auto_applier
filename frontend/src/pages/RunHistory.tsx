import { useQuery } from '@tanstack/react-query';
import {
  History, CheckCircle2, XCircle, Clock, Zap, Eye, AlertTriangle,
  RefreshCw, AlertCircle,
} from 'lucide-react';
import { runsApi } from '../lib/api';
import type { RunItem } from '../lib/api';
import { StatusBadge } from '../components/StatusBadge';
import { format, formatDistanceToNow } from 'date-fns';

interface StatChipProps {
  icon: React.ReactNode;
  label: string;
  value: number;
  color?: string;
}

function StatChip({ icon, label, value, color }: StatChipProps) {
  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 5,
      background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)',
      padding: '5px 10px', fontSize: '0.8125rem',
    }}>
      <span style={{ color: color || 'var(--muted)', display: 'flex', alignItems: 'center' }}>
        {icon}
      </span>
      <span style={{ fontWeight: 700, color: 'var(--text)' }}>{value}</span>
      <span style={{ color: 'var(--muted)' }}>{label}</span>
    </div>
  );
}

function RunCard({ run }: { run: RunItem }) {
  const duration = run.completed_at
    ? `${Math.round((new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000)}s`
    : null;

  return (
    <div className="card" style={{ padding: '20px 24px' }}>
      {/* Header row */}
      <div style={{
        display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between',
        flexWrap: 'wrap', gap: 12, marginBottom: 14,
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
            <StatusBadge status={run.status} />
            <span style={{
              fontSize: '0.75rem', color: 'var(--muted)',
              background: 'var(--surface-2)', borderRadius: 99,
              padding: '2px 8px', fontWeight: 500,
              textTransform: 'capitalize',
            }}>
              {run.trigger}
            </span>
          </div>
          <div style={{ fontSize: '0.9375rem', fontWeight: 600, color: 'var(--text)' }}>
            {format(new Date(run.started_at), 'MMMM d, yyyy · h:mm a')}
          </div>
          <div style={{ fontSize: '0.8125rem', color: 'var(--muted)', marginTop: 2 }}>
            {formatDistanceToNow(new Date(run.started_at), { addSuffix: true })}
            {duration && ` · ${duration} duration`}
          </div>
        </div>

        {run.status === 'running' && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 6,
            color: 'var(--warning)', fontSize: '0.875rem', fontWeight: 600,
          }}>
            <RefreshCw size={14} style={{ animation: 'spin 1.5s linear infinite' }} />
            Running…
          </div>
        )}
      </div>

      {/* Stat chips */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
        <StatChip
          icon={<Zap size={13} />}
          label="sourced"
          value={run.sourced_count}
          color="var(--info)"
        />
        <StatChip
          icon={<CheckCircle2 size={13} />}
          label="matched"
          value={run.matched_count}
          color="var(--accent)"
        />
        <StatChip
          icon={<Clock size={13} />}
          label="tailored"
          value={run.tailored_count}
          color="var(--accent)"
        />
        <StatChip
          icon={<CheckCircle2 size={13} />}
          label="submitted"
          value={run.submitted_count}
          color="var(--success)"
        />
        {run.review_count > 0 && (
          <StatChip
            icon={<Eye size={13} />}
            label="to review"
            value={run.review_count}
            color="var(--warning)"
          />
        )}
        {run.failed_count > 0 && (
          <StatChip
            icon={<XCircle size={13} />}
            label="failed"
            value={run.failed_count}
            color="var(--danger)"
          />
        )}
      </div>

      {/* Error message */}
      {run.error_message && (
        <div style={{
          marginTop: 12, display: 'flex', gap: 8, alignItems: 'flex-start',
          background: 'var(--danger-light)', border: '1px solid rgba(179,64,31,0.15)',
          borderRadius: 'var(--radius-sm)', padding: '10px 12px',
          fontSize: '0.8125rem', color: 'var(--danger)',
        }}>
          <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: 1 }} />
          {run.error_message}
        </div>
      )}
    </div>
  );
}

function EmptyState() {
  return (
    <div style={{
      textAlign: 'center', padding: '80px 24px',
      display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12,
    }}>
      <History size={52} style={{ color: 'var(--border-2)' }} />
      <h3>No runs yet</h3>
      <p style={{ color: 'var(--muted)', fontSize: '0.9375rem', maxWidth: 360 }}>
        Once you trigger the agent (via the Dashboard or schedule), run history will appear here.
      </p>
    </div>
  );
}

export function RunHistoryPage() {
  const { data: runs, isLoading, error, refetch } = useQuery({
    queryKey: ['runs'],
    queryFn: runsApi.list,
    refetchInterval: 15_000,
  });

  return (
    <div style={{ padding: '36px 32px', maxWidth: 860, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ marginBottom: 4 }}>Run History</h1>
        <p style={{ color: 'var(--muted)', fontSize: '0.9375rem' }}>
          Every time the agent has run, with its outcomes
        </p>
      </div>

      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} style={{
              height: 140, background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: 'var(--radius)',
              animation: 'pulse 1.5s ease-in-out infinite',
              animationDelay: `${i * 0.1}s`,
            }} />
          ))}
          <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }`}</style>
        </div>
      ) : error ? (
        <div style={{ textAlign: 'center', padding: 48 }}>
          <AlertCircle size={40} style={{ color: 'var(--danger)', marginBottom: 12 }} />
          <h3 style={{ marginBottom: 8 }}>Failed to load run history</h3>
          <p style={{ color: 'var(--muted)', marginBottom: 16 }}>
            {error instanceof Error ? error.message : 'An error occurred'}
          </p>
          <button onClick={() => refetch()} className="btn btn-secondary">
            <RefreshCw size={16} /> Retry
          </button>
        </div>
      ) : !runs || runs.length === 0 ? (
        <EmptyState />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }} className="stagger">
          {runs.map(run => <RunCard key={run.id} run={run} />)}
        </div>
      )}

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}
