import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeft, MapPin, Wifi, ExternalLink, CheckCircle2, XCircle,
  FileText, Mail, MessageSquare, AlertTriangle, Loader2, RefreshCw,
} from 'lucide-react';
import { jobsApi, applicationsApi } from '../lib/api';
import { StatusBadge } from '../components/StatusBadge';
import { MatchScore } from '../components/MatchScore';

type Tab = 'description' | 'resume' | 'cover_letter' | 'answers';

const TABS: { id: Tab; label: string; icon: React.ReactNode }[] = [
  { id: 'description', label: 'Description', icon: <FileText size={15} /> },
  { id: 'resume', label: 'Tailored Resume', icon: <FileText size={15} /> },
  { id: 'cover_letter', label: 'Cover Letter', icon: <Mail size={15} /> },
  { id: 'answers', label: 'Answers', icon: <MessageSquare size={15} /> },
];

function ConfirmDialog({
  action, onConfirm, onCancel, loading,
}: {
  action: 'approve' | 'skip';
  onConfirm: () => void;
  onCancel: () => void;
  loading: boolean;
}) {
  return (
    <div style={{
      position: 'fixed', inset: 0, background: 'rgba(28,26,23,0.5)',
      zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: 16,
    }}>
      <div style={{
        background: 'var(--surface)', borderRadius: 'var(--radius-lg)',
        boxShadow: 'var(--shadow-lg)', padding: '32px', maxWidth: 400, width: '100%',
        animation: 'scaleIn 0.2s ease',
      }}>
        <h3 style={{ marginBottom: 8 }}>
          {action === 'approve' ? '✅ Approve & Submit' : '⏭ Skip this job'}
        </h3>
        <p style={{ color: 'var(--muted)', fontSize: '0.9375rem', lineHeight: 1.6 }}>
          {action === 'approve'
            ? 'This will instruct the agent to submit your application immediately. Are you sure?'
            : 'This job will be marked as skipped and removed from your review queue.'}
        </p>
        <div style={{ display: 'flex', gap: 10, marginTop: 24, justifyContent: 'flex-end' }}>
          <button onClick={onCancel} className="btn btn-secondary" disabled={loading}>
            Cancel
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className={`btn ${action === 'approve' ? 'btn-primary' : 'btn-danger'}`}
          >
            {loading
              ? <><Loader2 size={15} style={{ animation: 'spin 1s linear infinite' }} /> Processing…</>
              : action === 'approve' ? 'Approve & Submit' : 'Skip Job'}
          </button>
        </div>
      </div>
      <style>{`
        @keyframes scaleIn { from { transform: scale(0.92); opacity: 0; } to { transform: scale(1); opacity: 1; } }
        @keyframes spin { to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}

export function JobReviewPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<Tab>('description');
  const [confirmAction, setConfirmAction] = useState<'approve' | 'skip' | null>(null);
  const [actionResult, setActionResult] = useState('');

  const { data: job, isLoading, error } = useQuery({
    queryKey: ['job', id],
    queryFn: () => jobsApi.get(id!),
    enabled: !!id,
  });

  // We also try to get the application (for cover letter, resume, answers)
  const { data: appList } = useQuery({
    queryKey: ['applications', 'by-job', id],
    queryFn: () => applicationsApi.list({ status: 'NEEDS_REVIEW', limit: 50 }),
    enabled: !!id,
  });
  const app = appList?.find(a => a.job_id === id);

  const { data: appDetail } = useQuery({
    queryKey: ['application', app?.id],
    queryFn: () => applicationsApi.get(app!.id),
    enabled: !!app?.id,
  });

  const approveMutation = useMutation({
    mutationFn: () => applicationsApi.approve(app!.id),
    onSuccess: () => {
      setConfirmAction(null);
      setActionResult('Application approved! The agent will submit shortly.');
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
    },
  });

  const skipMutation = useMutation({
    mutationFn: () => applicationsApi.skip(app!.id),
    onSuccess: () => {
      setConfirmAction(null);
      setActionResult('Job skipped.');
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
    },
  });

  if (isLoading) {
    return (
      <div style={{ padding: '36px 32px', maxWidth: 860, margin: '0 auto' }}>
        <div style={{ height: 20, width: 100, background: 'var(--surface-2)', borderRadius: 4, marginBottom: 24 }} />
        {[200, 120, 300].map((h, i) => (
          <div key={i} style={{
            height: h, background: 'var(--surface-2)', borderRadius: 'var(--radius)',
            marginBottom: 16, animation: 'pulse 1.5s ease-in-out infinite',
          }} />
        ))}
        <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }`}</style>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div style={{ padding: '36px 32px', textAlign: 'center', paddingTop: 80 }}>
        <AlertTriangle size={48} style={{ color: 'var(--danger)', marginBottom: 12 }} />
        <h3>Job not found</h3>
        <p style={{ color: 'var(--muted)', marginBottom: 20 }}>
          {error instanceof Error ? error.message : 'Could not load this job.'}
        </p>
        <button onClick={() => navigate('/jobs')} className="btn btn-secondary">
          <ArrowLeft size={16} /> Back to Jobs
        </button>
      </div>
    );
  }

  const isNeedsReview = job.status === 'NEEDS_REVIEW';
  const mutationLoading = approveMutation.isPending || skipMutation.isPending;

  return (
    <div style={{ padding: '28px 32px', maxWidth: 860, margin: '0 auto' }} className="animate-in">
      {/* Back */}
      <button
        onClick={() => navigate('/jobs')}
        className="btn btn-ghost btn-sm"
        style={{ marginBottom: 20, paddingLeft: 4 }}
      >
        <ArrowLeft size={16} /> Back to Jobs
      </button>

      {/* Job header card */}
      <div className="card" style={{ padding: '24px 28px', marginBottom: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 16, flexWrap: 'wrap' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
              <StatusBadge status={job.status} />
              <span className="badge badge-muted" style={{ textTransform: 'capitalize' }}>{job.source}</span>
            </div>
            <h2 style={{ marginBottom: 4, fontSize: '1.375rem' }}>{job.title}</h2>
            <div style={{ fontSize: '1rem', color: 'var(--muted)', fontWeight: 500, marginBottom: 10 }}>
              {job.company}
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, alignItems: 'center' }}>
              {job.location && (
                <span style={{ display: 'flex', alignItems: 'center', gap: 4, color: 'var(--muted)', fontSize: '0.875rem' }}>
                  <MapPin size={14} />{job.location}
                </span>
              )}
              {job.remote && (
                <span className="badge badge-accent"><Wifi size={10} />Remote</span>
              )}
              <a
                href={job.apply_url}
                target="_blank"
                rel="noopener noreferrer"
                className="badge badge-muted"
                style={{ textDecoration: 'none', gap: 4 }}
              >
                <ExternalLink size={10} />View posting
              </a>
            </div>
          </div>
          <MatchScore score={job.match_score} size={56} showLabel />
        </div>

        {/* Why matched */}
        {job.match_reasons.length > 0 && (
          <div style={{ marginTop: 16 }}>
            <div style={{ fontSize: '0.8125rem', color: 'var(--muted)', fontWeight: 600, marginBottom: 6, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
              Why it matched
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {job.match_reasons.map(r => (
                <span key={r} style={{
                  display: 'inline-flex', alignItems: 'center', gap: 4,
                  background: 'var(--accent-light)', color: 'var(--accent)',
                  border: '1px solid rgba(15,118,110,0.2)',
                  borderRadius: 99, padding: '3px 10px',
                  fontSize: '0.8rem', fontWeight: 500,
                }}>
                  ✓ {r}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Skills */}
        {(job.matched_skills.length > 0 || job.missing_skills.length > 0) && (
          <div style={{ display: 'flex', gap: 24, marginTop: 16, flexWrap: 'wrap' }}>
            {job.matched_skills.length > 0 && (
              <div>
                <div style={{ fontSize: '0.75rem', color: 'var(--success)', fontWeight: 600, marginBottom: 4 }}>
                  MATCHED SKILLS
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                  {job.matched_skills.map(s => (
                    <span key={s} className="badge badge-success">{s}</span>
                  ))}
                </div>
              </div>
            )}
            {job.missing_skills.length > 0 && (
              <div>
                <div style={{ fontSize: '0.75rem', color: 'var(--muted)', fontWeight: 600, marginBottom: 4 }}>
                  NOT MATCHED
                </div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
                  {job.missing_skills.map(s => (
                    <span key={s} className="badge badge-muted">{s}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Needs Review actions */}
      {isNeedsReview && app && (
        <div style={{
          background: 'var(--accent-light)', border: '1.5px solid rgba(15,118,110,0.25)',
          borderRadius: 'var(--radius)', padding: '16px 20px',
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          gap: 12, flexWrap: 'wrap', marginBottom: 20,
        }}>
          <div>
            <div style={{ fontWeight: 700, color: 'var(--accent)' }}>Action required</div>
            <div style={{ color: 'var(--accent)', fontSize: '0.875rem', opacity: 0.85 }}>
              Review the details below then approve or skip
            </div>
          </div>
          <div style={{ display: 'flex', gap: 10 }}>
            <button
              onClick={() => setConfirmAction('skip')}
              className="btn btn-secondary btn-sm"
              disabled={mutationLoading}
            >
              <XCircle size={15} />Skip
            </button>
            <button
              onClick={() => setConfirmAction('approve')}
              className="btn btn-primary btn-sm"
              disabled={mutationLoading}
            >
              <CheckCircle2 size={15} />Approve & Submit
            </button>
          </div>
        </div>
      )}

      {/* Success result */}
      {actionResult && (
        <div style={{
          background: 'var(--success-light)', color: 'var(--success)',
          border: '1px solid rgba(47,125,79,0.2)',
          borderRadius: 'var(--radius-sm)', padding: '12px 16px',
          marginBottom: 20, display: 'flex', alignItems: 'center', gap: 8,
          fontSize: '0.9375rem',
        }}>
          <CheckCircle2 size={16} />{actionResult}
        </div>
      )}

      {/* Tabs */}
      <div style={{
        display: 'flex', borderBottom: '2px solid var(--border)',
        marginBottom: 24, gap: 0, overflowX: 'auto',
      }}>
        {TABS.map(t => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            style={{
              display: 'flex', alignItems: 'center', gap: 7,
              padding: '10px 16px',
              fontSize: '0.9rem', fontWeight: 600,
              fontFamily: 'var(--font-body)',
              border: 'none', background: 'none', cursor: 'pointer',
              color: activeTab === t.id ? 'var(--accent)' : 'var(--muted)',
              borderBottom: `2px solid ${activeTab === t.id ? 'var(--accent)' : 'transparent'}`,
              marginBottom: '-2px',
              transition: 'var(--transition-fast)', whiteSpace: 'nowrap',
            }}
          >
            {t.icon}{t.label}
          </button>
        ))}
      </div>

      {/* Tab content */}
      <div className="card" style={{ padding: '24px 28px', minHeight: 300 }}>
        {activeTab === 'description' && (
          <div style={{ color: 'var(--text-2)', fontSize: '0.9375rem', lineHeight: 1.75, whiteSpace: 'pre-wrap' }}>
            {job.description || <span style={{ color: 'var(--muted)' }}>No description available.</span>}
          </div>
        )}

        {activeTab === 'resume' && (
          <div>
            {appDetail?.tailored_profile ? (
              <div>
                <p style={{ color: 'var(--muted)', fontSize: '0.875rem', marginBottom: 16 }}>
                  This resume was tailored specifically for this position by the AI agent.
                </p>
                <pre style={{
                  background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)',
                  padding: 16, fontSize: '0.8125rem', fontFamily: 'monospace',
                  overflowX: 'auto', color: 'var(--text-2)',
                  whiteSpace: 'pre-wrap', wordBreak: 'break-word',
                }}>
                  {JSON.stringify(appDetail.tailored_profile, null, 2)}
                </pre>
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '40px 0', color: 'var(--muted)' }}>
                <FileText size={40} style={{ color: 'var(--border-2)', marginBottom: 12 }} />
                <p>Tailored resume not yet available for this job.</p>
              </div>
            )}
          </div>
        )}

        {activeTab === 'cover_letter' && (
          <div>
            {appDetail?.cover_letter ? (
              <div style={{ color: 'var(--text-2)', fontSize: '0.9375rem', lineHeight: 1.8, whiteSpace: 'pre-wrap' }}>
                {appDetail.cover_letter}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '40px 0', color: 'var(--muted)' }}>
                <Mail size={40} style={{ color: 'var(--border-2)', marginBottom: 12 }} />
                <p>Cover letter not yet generated for this job.</p>
              </div>
            )}
          </div>
        )}

        {activeTab === 'answers' && (
          <div>
            {appDetail?.screening_answers && Object.keys(appDetail.screening_answers).length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                {Object.entries(appDetail.screening_answers).map(([q, a]) => (
                  <div key={q} style={{
                    background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)',
                    padding: '14px 16px',
                  }}>
                    <div style={{ fontWeight: 600, fontSize: '0.875rem', color: 'var(--text-2)', marginBottom: 6 }}>
                      {q}
                    </div>
                    <div style={{ color: 'var(--text)', fontSize: '0.9375rem' }}>{a}</div>
                  </div>
                ))}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '40px 0', color: 'var(--muted)' }}>
                <MessageSquare size={40} style={{ color: 'var(--border-2)', marginBottom: 12 }} />
                <p>No screening answers for this job.</p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Confirm dialog */}
      {confirmAction && (
        <ConfirmDialog
          action={confirmAction}
          onConfirm={() => {
            if (confirmAction === 'approve') approveMutation.mutate();
            else skipMutation.mutate();
          }}
          onCancel={() => setConfirmAction(null)}
          loading={mutationLoading}
        />
      )}

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}
