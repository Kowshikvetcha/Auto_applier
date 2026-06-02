import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search, MapPin, Wifi, Briefcase, RefreshCw, AlertCircle } from 'lucide-react';
import { jobsApi } from '../lib/api';
import type { JobListItem } from '../lib/api';
import { StatusBadge } from '../components/StatusBadge';
import { MatchScore } from '../components/MatchScore';

const STATUS_OPTIONS = [
  { value: '', label: 'All Statuses' },
  { value: 'SOURCED', label: 'Sourced' },
  { value: 'RANKED', label: 'Ranked' },
  { value: 'TAILORED', label: 'Tailored' },
  { value: 'NEEDS_REVIEW', label: 'Needs Review' },
  { value: 'SUBMITTED', label: 'Applied' },
  { value: 'SKIPPED', label: 'Skipped' },
  { value: 'FAILED', label: 'Failed' },
];

const SOURCE_OPTIONS = [
  { value: '', label: 'All Sources' },
  { value: 'greenhouse', label: 'Greenhouse' },
  { value: 'lever', label: 'Lever' },
  { value: 'workday', label: 'Workday' },
  { value: 'ashby', label: 'Ashby' },
];

function JobCardSkeleton() {
  return (
    <div style={{
      background: 'var(--surface)', border: '1.5px solid var(--border)',
      borderRadius: 'var(--radius)', padding: '20px 24px',
      display: 'flex', alignItems: 'center', gap: 20,
    }}>
      <div style={{ width: 44, height: 44, background: 'var(--surface-2)', borderRadius: '50%', flexShrink: 0 }} />
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 8 }}>
        <div style={{ height: 16, width: '55%', background: 'var(--surface-2)', borderRadius: 4 }} />
        <div style={{ height: 14, width: '35%', background: 'var(--surface-2)', borderRadius: 4 }} />
        <div style={{ display: 'flex', gap: 8 }}>
          <div style={{ height: 22, width: 70, background: 'var(--surface-2)', borderRadius: 99 }} />
          <div style={{ height: 22, width: 55, background: 'var(--surface-2)', borderRadius: 99 }} />
        </div>
      </div>
      <div style={{ width: 44, height: 44, background: 'var(--surface-2)', borderRadius: '50%', flexShrink: 0 }} />
      <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }`}</style>
    </div>
  );
}

function CompanyAvatar({ company }: { company: string }) {
  return (
    <div style={{
      width: 44, height: 44, borderRadius: 10,
      background: 'var(--accent-light)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      fontFamily: 'var(--font-display)', fontWeight: 700,
      fontSize: '1rem', color: 'var(--accent)', flexShrink: 0,
      border: '1px solid rgba(15,118,110,0.15)',
    }}>
      {company.slice(0, 2).toUpperCase()}
    </div>
  );
}

function JobCard({ job }: { job: JobListItem }) {
  const navigate = useNavigate();
  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => navigate(`/jobs/${job.id}`)}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') navigate(`/jobs/${job.id}`); }}
      style={{
        background: 'var(--surface)',
        border: '1.5px solid var(--border)',
        borderRadius: 'var(--radius)',
        padding: '18px 24px',
        display: 'flex', alignItems: 'flex-start', gap: 16,
        cursor: 'pointer',
        transition: 'var(--transition)',
        userSelect: 'none',
      }}
      className="job-card"
    >
      <CompanyAvatar company={job.company} />
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
          <div style={{ minWidth: 0 }}>
            <div style={{
              fontWeight: 700, fontSize: '0.9375rem', color: 'var(--text)',
              whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
            }}>
              {job.title}
            </div>
            <div style={{ color: 'var(--muted)', fontSize: '0.875rem', marginTop: 2 }}>
              {job.company}
            </div>
          </div>
          <MatchScore score={job.match_score} size={44} showLabel={false} />
        </div>

        {/* Chips row */}
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginTop: 10, alignItems: 'center' }}>
          {job.location && (
            <span style={{
              display: 'inline-flex', alignItems: 'center', gap: 3,
              fontSize: '0.75rem', color: 'var(--muted)', fontWeight: 500,
            }}>
              <MapPin size={12} />{job.location}
            </span>
          )}
          {job.remote && (
            <span className="badge badge-accent">
              <Wifi size={10} />Remote
            </span>
          )}
          <StatusBadge status={job.status} size="sm" />
          <span className="badge badge-muted" style={{ textTransform: 'capitalize' }}>
            {job.source}
          </span>
        </div>

        {/* Why-matched chips */}
        {job.match_reasons.length > 0 && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginTop: 8 }}>
            {job.match_reasons.slice(0, 4).map((r) => (
              <span key={r} style={{
                display: 'inline-block', padding: '2px 8px',
                background: 'var(--surface-2)', border: '1px solid var(--border)',
                borderRadius: 99, fontSize: '0.7rem', color: 'var(--text-2)', fontWeight: 500,
              }}>
                ✓ {r}
              </span>
            ))}
            {job.match_reasons.length > 4 && (
              <span style={{
                display: 'inline-block', padding: '2px 8px',
                background: 'var(--surface-2)', borderRadius: 99,
                fontSize: '0.7rem', color: 'var(--muted)',
              }}>
                +{job.match_reasons.length - 4} more
              </span>
            )}
          </div>
        )}
      </div>

      <style>{`
        .job-card:hover {
          box-shadow: var(--shadow-md) !important;
          border-color: rgba(15,118,110,0.25) !important;
          transform: translateY(-1px);
        }
      `}</style>
    </div>
  );
}

function EmptyState({ filtered }: { filtered: boolean }) {
  return (
    <div style={{
      textAlign: 'center', padding: '72px 24px',
      display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 12,
    }}>
      <Briefcase size={48} style={{ color: 'var(--border-2)' }} />
      <h3>{filtered ? 'No matches for your filters' : 'No job matches yet'}</h3>
      <p style={{ color: 'var(--muted)', fontSize: '0.9375rem', maxWidth: 380 }}>
        {filtered
          ? 'Try adjusting or clearing your filters to see more results.'
          : 'Run the agent to start discovering and matching jobs to your profile.'}
      </p>
    </div>
  );
}

const selectStyle: React.CSSProperties = {
  padding: '8px 14px',
  fontFamily: 'var(--font-body)',
  fontSize: '0.875rem',
  color: 'var(--text)',
  background: 'var(--surface)',
  border: '1.5px solid var(--border)',
  borderRadius: 'var(--radius-sm)',
  cursor: 'pointer',
  minHeight: 40,
  outline: 'none',
};

export function JobsPage() {
  const [statusFilter, setStatusFilter] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [search, setSearch] = useState('');

  const { data: jobs, isLoading, error, refetch } = useQuery({
    queryKey: ['jobs', statusFilter, sourceFilter],
    queryFn: () => jobsApi.list({
      status: statusFilter || undefined,
      source: sourceFilter || undefined,
      limit: 100,
    }),
  });

  const filtered = useMemo(() => {
    if (!jobs) return [];
    const q = search.toLowerCase();
    if (!q) return jobs;
    return jobs.filter(j =>
      j.title.toLowerCase().includes(q) ||
      j.company.toLowerCase().includes(q) ||
      j.location?.toLowerCase().includes(q)
    );
  }, [jobs, search]);

  const hasFilters = !!(statusFilter || sourceFilter || search);

  return (
    <div style={{ padding: '36px 32px', maxWidth: 900, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 24 }}>
        <h1 style={{ marginBottom: 4 }}>Job Matches</h1>
        <p style={{ color: 'var(--muted)', fontSize: '0.9375rem' }}>
          {isLoading ? 'Loading…' : `${jobs?.length ?? 0} job${jobs?.length !== 1 ? 's' : ''} matched to your profile`}
        </p>
      </div>

      {/* Filter bar */}
      <div style={{
        display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 24,
        background: 'var(--surface)', border: '1px solid var(--border)',
        borderRadius: 'var(--radius)', padding: '14px 16px',
        alignItems: 'center',
      }}>
        {/* Search */}
        <div style={{ position: 'relative', flex: '1 1 200px', minWidth: 0 }}>
          <Search size={15} style={{
            position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)',
            color: 'var(--muted-2)', pointerEvents: 'none',
          }} />
          <input
            type="search"
            placeholder="Search title, company…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            style={{
              ...selectStyle,
              paddingLeft: 32,
              width: '100%',
            }}
          />
        </div>

        <select value={statusFilter} onChange={e => setStatusFilter(e.target.value)} style={selectStyle}>
          {STATUS_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        <select value={sourceFilter} onChange={e => setSourceFilter(e.target.value)} style={selectStyle}>
          {SOURCE_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        {hasFilters && (
          <button
            onClick={() => { setStatusFilter(''); setSourceFilter(''); setSearch(''); }}
            className="btn btn-ghost btn-sm"
          >
            Clear
          </button>
        )}
      </div>

      {/* Content */}
      {error ? (
        <div style={{ textAlign: 'center', padding: 48 }}>
          <AlertCircle size={40} style={{ color: 'var(--danger)', marginBottom: 12 }} />
          <h3>Failed to load jobs</h3>
          <p style={{ color: 'var(--muted)', marginBottom: 16 }}>
            {error instanceof Error ? error.message : 'An error occurred'}
          </p>
          <button onClick={() => refetch()} className="btn btn-secondary">
            <RefreshCw size={16} /> Retry
          </button>
        </div>
      ) : isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {Array.from({ length: 5 }).map((_, i) => <JobCardSkeleton key={i} />)}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState filtered={hasFilters} />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }} className="stagger">
          {filtered.map(job => <JobCard key={job.id} job={job} />)}
        </div>
      )}
    </div>
  );
}
