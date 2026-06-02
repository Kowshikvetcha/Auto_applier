import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Download, ExternalLink, ClipboardList, AlertCircle, RefreshCw,
} from 'lucide-react';
import { applicationsApi } from '../lib/api';
import type { ApplicationItem } from '../lib/api';
import { StatusBadge } from '../components/StatusBadge';
import { format } from 'date-fns';

type StatusTab = 'ALL' | 'NEEDS_REVIEW' | 'SUBMITTED' | 'SKIPPED' | 'FAILED';

const TABS: { id: StatusTab; label: string }[] = [
  { id: 'ALL', label: 'All' },
  { id: 'NEEDS_REVIEW', label: 'Needs Review' },
  { id: 'SUBMITTED', label: 'Applied' },
  { id: 'SKIPPED', label: 'Skipped' },
  { id: 'FAILED', label: 'Failed' },
];

const METHOD_LABELS: Record<string, string> = {
  direct_api: 'Direct API',
  browser: 'Browser',
  manual: 'Manual',
};

function EmptyState({ status }: { status: StatusTab }) {
  const messages: Record<StatusTab, string> = {
    ALL: 'No applications yet. Run the agent to start applying!',
    NEEDS_REVIEW: 'No jobs awaiting review. Great job staying caught up!',
    SUBMITTED: 'No applications submitted yet.',
    SKIPPED: 'No skipped applications.',
    FAILED: 'No failed applications. Things are running smoothly!',
  };
  return (
    <tr>
      <td colSpan={6}>
        <div style={{
          textAlign: 'center', padding: '64px 24px',
          display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10,
        }}>
          <ClipboardList size={44} style={{ color: 'var(--border-2)' }} />
          <h4>{messages[status]}</h4>
        </div>
      </td>
    </tr>
  );
}

function ApplicationRow({ app }: { app: ApplicationItem }) {
  const navigate = useNavigate();
  const date = app.submitted_at || app.created_at;
  return (
    <tr
      style={{ cursor: 'pointer', transition: 'var(--transition-fast)' }}
      className="app-row"
      onClick={() => navigate(`/jobs/${app.job_id}`)}
    >
      <td style={{ padding: '14px 16px', fontWeight: 600, fontSize: '0.9rem', color: 'var(--text)' }}>
        {app.job_company}
      </td>
      <td style={{ padding: '14px 16px', color: 'var(--text-2)', fontSize: '0.875rem', maxWidth: 250 }}>
        <div style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
          {app.job_title}
        </div>
      </td>
      <td style={{ padding: '14px 16px' }}>
        <StatusBadge status={app.status} size="sm" />
      </td>
      <td style={{ padding: '14px 16px', color: 'var(--muted)', fontSize: '0.8125rem' }}>
        {METHOD_LABELS[app.submit_method] || app.submit_method || '—'}
      </td>
      <td style={{ padding: '14px 16px', color: 'var(--muted)', fontSize: '0.8125rem', whiteSpace: 'nowrap' }}>
        {date ? format(new Date(date), 'MMM d, yyyy') : '—'}
      </td>
      <td style={{ padding: '14px 16px' }}>
        <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
          {app.status === 'NEEDS_REVIEW' && (
            <button
              onClick={(e) => { e.stopPropagation(); navigate(`/jobs/${app.job_id}`); }}
              className="btn btn-primary btn-sm"
            >
              Review
            </button>
          )}
          <a
            href={`#`}
            onClick={(e) => e.stopPropagation()}
            className="btn btn-ghost btn-sm"
            title="View job posting"
          >
            <ExternalLink size={13} />
          </a>
        </div>
      </td>
    </tr>
  );
}

export function ApplicationsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialStatus = (searchParams.get('status') as StatusTab) || 'ALL';
  const [activeTab, setActiveTab] = useState<StatusTab>(initialStatus);

  // Sync URL param → tab state
  useEffect(() => {
    const s = searchParams.get('status') as StatusTab | null;
    if (s && TABS.some(t => t.id === s)) setActiveTab(s);
  }, [searchParams]);

  function switchTab(t: StatusTab) {
    setActiveTab(t);
    if (t === 'ALL') {
      setSearchParams({});
    } else {
      setSearchParams({ status: t });
    }
  }

  const { data: applications, isLoading, error, refetch } = useQuery({
    queryKey: ['applications', activeTab],
    queryFn: () => applicationsApi.list({
      status: activeTab === 'ALL' ? undefined : activeTab,
      limit: 200,
    }),
  });

  const exportUrl = applicationsApi.exportCsv();

  return (
    <div style={{ padding: '36px 32px', maxWidth: 1100, margin: '0 auto' }}>
      {/* Header */}
      <div style={{
        display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between',
        flexWrap: 'wrap', gap: 16, marginBottom: 24,
      }}>
        <div>
          <h1 style={{ marginBottom: 4 }}>Applications</h1>
          <p style={{ color: 'var(--muted)', fontSize: '0.9375rem' }}>
            Track every job the agent has processed
          </p>
        </div>
        <a
          href={exportUrl}
          download
          className="btn btn-secondary btn-sm"
          style={{ textDecoration: 'none' }}
        >
          <Download size={15} />Export CSV
        </a>
      </div>

      {/* Status Tabs */}
      <div style={{
        display: 'flex', borderBottom: '2px solid var(--border)',
        marginBottom: 0, gap: 0, overflowX: 'auto',
      }}>
        {TABS.map(t => (
          <button
            key={t.id}
            onClick={() => switchTab(t.id)}
            style={{
              padding: '10px 18px',
              fontSize: '0.9rem', fontWeight: 600,
              fontFamily: 'var(--font-body)',
              border: 'none', background: 'none', cursor: 'pointer',
              color: activeTab === t.id ? 'var(--accent)' : 'var(--muted)',
              borderBottom: `2px solid ${activeTab === t.id ? 'var(--accent)' : 'transparent'}`,
              marginBottom: '-2px',
              transition: 'var(--transition-fast)', whiteSpace: 'nowrap',
            }}
          >
            {t.label}
            {!isLoading && applications && activeTab === t.id && (
              <span style={{
                marginLeft: 6, fontSize: '0.75rem',
                background: activeTab === t.id ? 'var(--accent-light)' : 'var(--surface-2)',
                color: activeTab === t.id ? 'var(--accent)' : 'var(--muted)',
                borderRadius: 99, padding: '1px 7px',
              }}>
                {applications.length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Table card */}
      <div style={{
        background: 'var(--surface)', border: '1px solid var(--border)',
        borderRadius: '0 0 var(--radius) var(--radius)',
        boxShadow: 'var(--shadow)', overflow: 'hidden',
      }}>
        {error ? (
          <div style={{ padding: 48, textAlign: 'center' }}>
            <AlertCircle size={40} style={{ color: 'var(--danger)', marginBottom: 12 }} />
            <h3 style={{ marginBottom: 8 }}>Failed to load applications</h3>
            <p style={{ color: 'var(--muted)', marginBottom: 16 }}>
              {error instanceof Error ? error.message : 'An error occurred'}
            </p>
            <button onClick={() => refetch()} className="btn btn-secondary">
              <RefreshCw size={16} /> Retry
            </button>
          </div>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid var(--border)', background: 'var(--surface-2)' }}>
                  {['Company', 'Title', 'Status', 'Method', 'Date', 'Actions'].map(col => (
                    <th key={col} style={{
                      padding: '11px 16px', textAlign: 'left',
                      fontSize: '0.75rem', fontWeight: 700,
                      color: 'var(--muted)', textTransform: 'uppercase', letterSpacing: '0.06em',
                      whiteSpace: 'nowrap',
                    }}>
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {isLoading ? (
                  Array.from({ length: 5 }).map((_, i) => (
                    <tr key={i}>
                      {Array.from({ length: 6 }).map((_, j) => (
                        <td key={j} style={{ padding: '14px 16px' }}>
                          <div style={{
                            height: 16, background: 'var(--surface-2)',
                            borderRadius: 4, width: j === 0 ? '80%' : j === 1 ? '90%' : '60%',
                            animation: 'pulse 1.5s ease-in-out infinite',
                          }} />
                        </td>
                      ))}
                    </tr>
                  ))
                ) : !applications || applications.length === 0 ? (
                  <EmptyState status={activeTab} />
                ) : (
                  applications.map(app => <ApplicationRow key={app.id} app={app} />)
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <style>{`
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }
        .app-row:hover { background: var(--surface-2); }
        .app-row td { border-bottom: 1px solid var(--border); }
      `}</style>
    </div>
  );
}
