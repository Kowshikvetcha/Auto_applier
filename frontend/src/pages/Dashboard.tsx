import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts';
import {
  Briefcase, Clock, CheckCircle2, Send, Play, AlertTriangle, RefreshCw,
  TrendingUp, Loader2,
} from 'lucide-react';
import { runsApi } from '../lib/api';
import { useAuth } from '../lib/auth';
import { SummaryCard } from '../components/SummaryCard';
import { StatusBadge } from '../components/StatusBadge';
import { format, subDays } from 'date-fns';

// Generate 7-day chart data (mock until backend supports time series)
function buildWeeklyData(appliedThisWeek: number) {
  const days = Array.from({ length: 7 }, (_, i) => {
    const d = subDays(new Date(), 6 - i);
    return {
      day: format(d, 'EEE'),
      applications: i === 6 ? appliedThisWeek : Math.floor(Math.random() * Math.max(1, appliedThisWeek)),
    };
  });
  return days;
}

const CustomTooltip = ({ active, payload, label }: {
  active?: boolean; payload?: { value: number }[]; label?: string;
}) => {
  if (active && payload?.length) {
    return (
      <div style={{
        background: 'var(--surface)', border: '1px solid var(--border)',
        borderRadius: 'var(--radius-sm)', padding: '8px 12px',
        boxShadow: 'var(--shadow)', fontSize: '0.875rem',
      }}>
        <div style={{ fontWeight: 600, color: 'var(--text)' }}>{label}</div>
        <div style={{ color: 'var(--accent)', marginTop: 2 }}>
          {payload[0].value} application{payload[0].value !== 1 ? 's' : ''}
        </div>
      </div>
    );
  }
  return null;
};

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [runSuccess, setRunSuccess] = useState('');

  const { data: stats, isLoading, error, refetch } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: runsApi.dashboardStats,
    refetchInterval: 30_000,
  });

  const triggerRun = useMutation({
    mutationFn: runsApi.trigger,
    onSuccess: (data) => {
      setRunSuccess(data.message || 'Run triggered successfully!');
      setTimeout(() => setRunSuccess(''), 4000);
      queryClient.invalidateQueries({ queryKey: ['dashboard-stats'] });
    },
  });

  const weeklyData = buildWeeklyData(stats?.applied_this_week ?? 0);
  const firstName = user?.email?.split('@')[0] ?? 'there';

  if (isLoading) {
    return (
      <div style={{ padding: '40px 32px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 32 }}>
          <div style={{ height: 32, width: 200, background: 'var(--surface-2)', borderRadius: 8, animation: 'pulse 1.5s ease-in-out infinite' }} />
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 16 }}>
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} style={{
              height: 110, background: 'var(--surface-2)', borderRadius: 'var(--radius)',
              animation: 'pulse 1.5s ease-in-out infinite',
              animationDelay: `${i * 0.1}s`,
            }} />
          ))}
        </div>
        <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }`}</style>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: '40px 32px' }}>
        <div style={{
          display: 'flex', flexDirection: 'column', alignItems: 'center',
          gap: 12, textAlign: 'center', paddingTop: 60,
        }}>
          <AlertTriangle size={48} style={{ color: 'var(--danger)' }} />
          <h3>Failed to load dashboard</h3>
          <p style={{ color: 'var(--muted)' }}>
            {error instanceof Error ? error.message : 'An error occurred'}
          </p>
          <button onClick={() => refetch()} className="btn btn-secondary">
            <RefreshCw size={16} /> Try again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: '36px 32px', maxWidth: 1100, margin: '0 auto' }} className="animate-in">
      {/* Header row */}
      <div style={{
        display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between',
        flexWrap: 'wrap', gap: 16, marginBottom: 28,
      }}>
        <div>
          <h1 style={{ marginBottom: 4 }}>Good to see you, {firstName} 👋</h1>
          <p style={{ color: 'var(--muted)', fontSize: '0.9375rem' }}>
            Here's your job application overview
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          {runSuccess && (
            <span style={{
              background: 'var(--success-light)', color: 'var(--success)',
              border: '1px solid rgba(47,125,79,0.2)',
              borderRadius: 'var(--radius-sm)', padding: '8px 14px',
              fontSize: '0.875rem', fontWeight: 500,
              display: 'flex', alignItems: 'center', gap: 6,
            }}>
              <CheckCircle2 size={15} /> {runSuccess}
            </span>
          )}
          <button
            onClick={() => triggerRun.mutate()}
            disabled={triggerRun.isPending}
            className="btn btn-primary"
          >
            {triggerRun.isPending
              ? <><Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> Running…</>
              : <><Play size={16} /> Run Now</>}
          </button>
        </div>
      </div>

      {/* Needs Review Banner */}
      {(stats?.awaiting_review ?? 0) > 0 && (
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          background: 'var(--accent-light)', border: '1.5px solid rgba(15,118,110,0.25)',
          borderRadius: 'var(--radius)', padding: '14px 20px', marginBottom: 24,
          flexWrap: 'wrap', gap: 12,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div style={{
              width: 36, height: 36,
              background: 'var(--accent)', borderRadius: '50%',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              color: '#fff', flexShrink: 0,
            }}>
              <AlertTriangle size={18} />
            </div>
            <div>
              <div style={{ fontWeight: 700, color: 'var(--accent)', fontSize: '0.9375rem' }}>
                {stats!.awaiting_review} job{stats!.awaiting_review !== 1 ? 's' : ''} awaiting your review
              </div>
              <div style={{ color: 'var(--accent)', fontSize: '0.8125rem', opacity: 0.8 }}>
                Approve or skip before the agent can apply
              </div>
            </div>
          </div>
          <button
            onClick={() => navigate('/applications?status=NEEDS_REVIEW')}
            className="btn btn-primary btn-sm"
          >
            Review Now →
          </button>
        </div>
      )}

      {/* Summary Cards */}
      <div className="stagger" style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
        gap: 16, marginBottom: 32,
      }}>
        <SummaryCard
          title="Awaiting Review"
          value={stats?.awaiting_review ?? 0}
          icon={<Clock size={20} />}
          variant={(stats?.awaiting_review ?? 0) > 0 ? 'warning' : 'default'}
          subtitle={(stats?.awaiting_review ?? 0) > 0 ? 'Action required' : 'All caught up!'}
          onClick={() => navigate('/applications?status=NEEDS_REVIEW')}
        />
        <SummaryCard
          title="Applied This Week"
          value={stats?.applied_this_week ?? 0}
          icon={<Send size={20} />}
          variant="accent"
          subtitle="In the last 7 days"
        />
        <SummaryCard
          title="Total Matched"
          value={stats?.total_matched ?? 0}
          icon={<Briefcase size={20} />}
          subtitle="Since you joined"
          onClick={() => navigate('/jobs')}
        />
        <SummaryCard
          title="Total Submitted"
          value={stats?.total_submitted ?? 0}
          icon={<CheckCircle2 size={20} />}
          subtitle="Applications sent"
          onClick={() => navigate('/applications')}
        />
      </div>

      {/* Chart + Latest Run */}
      <div style={{
        display: 'grid', gridTemplateColumns: '1fr 320px',
        gap: 20, alignItems: 'start',
      }} className="dashboard-grid">
        {/* Weekly chart */}
        <div className="card" style={{ padding: '24px 20px' }}>
          <div style={{
            display: 'flex', alignItems: 'center', gap: 10, marginBottom: 20,
          }}>
            <TrendingUp size={18} style={{ color: 'var(--accent)' }} />
            <h4 style={{ margin: 0, fontSize: '1rem' }}>Weekly Applications</h4>
          </div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={weeklyData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--border)" strokeDasharray="4 4" />
              <XAxis
                dataKey="day"
                tick={{ fontSize: 12, fill: 'var(--muted)', fontFamily: 'var(--font-body)' }}
                axisLine={false} tickLine={false}
              />
              <YAxis
                tick={{ fontSize: 12, fill: 'var(--muted)', fontFamily: 'var(--font-body)' }}
                axisLine={false} tickLine={false} allowDecimals={false}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'var(--surface-2)' }} />
              <Bar
                dataKey="applications" fill="var(--accent)"
                radius={[4, 4, 0, 0]} maxBarSize={40}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Latest run card */}
        <div className="card" style={{ padding: '20px 20px' }}>
          <h4 style={{ marginBottom: 16, fontSize: '1rem' }}>Latest Run</h4>
          {stats?.latest_run ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '0.875rem', color: 'var(--muted)' }}>Status</span>
                <StatusBadge status={stats.latest_run.status} />
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: '0.875rem', color: 'var(--muted)' }}>Started</span>
                <span style={{ fontSize: '0.875rem', color: 'var(--text-2)', fontWeight: 500 }}>
                  {format(new Date(stats.latest_run.started_at), 'MMM d, h:mm a')}
                </span>
              </div>
              {stats.latest_run.completed_at && (
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '0.875rem', color: 'var(--muted)' }}>Completed</span>
                  <span style={{ fontSize: '0.875rem', color: 'var(--text-2)', fontWeight: 500 }}>
                    {format(new Date(stats.latest_run.completed_at), 'h:mm a')}
                  </span>
                </div>
              )}
              <hr className="divider" style={{ margin: '4px 0' }} />
              <button
                onClick={() => navigate('/runs')}
                className="btn btn-ghost btn-sm"
                style={{ width: '100%', justifyContent: 'center' }}
              >
                View all runs →
              </button>
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '24px 0', color: 'var(--muted)' }}>
              <Play size={32} style={{ color: 'var(--border-2)', marginBottom: 8 }} />
              <p style={{ fontSize: '0.875rem' }}>No runs yet</p>
              <p style={{ fontSize: '0.8125rem', marginTop: 4 }}>
                Click <strong>Run Now</strong> to start
              </p>
            </div>
          )}
        </div>
      </div>

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
        @media (max-width: 860px) {
          .dashboard-grid { grid-template-columns: 1fr !important; }
        }
        @media (max-width: 600px) {
          div[style*="padding: '36px 32px'"] { padding: 24px 16px !important; }
        }
      `}</style>
    </div>
  );
}
