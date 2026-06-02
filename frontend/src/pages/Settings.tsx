import { useState, useEffect, KeyboardEvent } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  User, Search, MapPin, Bot, Calendar, Bell, Shield, Key,
  Plus, X, Check, Loader2, AlertCircle, CheckCircle2, ChevronDown,
  RefreshCw, Upload,
} from 'lucide-react';
import { settingsApi } from '../lib/api';
import type { UserSettings } from '../lib/api';
import { useAuth } from '../lib/auth';

// ─── Sub-components ──────────────────────────────────────────────────────────

function SectionCard({ title, icon, children }: {
  title: string; icon: React.ReactNode; children: React.ReactNode;
}) {
  return (
    <div className="card" style={{ padding: '24px 28px', marginBottom: 20 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 20 }}>
        <div style={{
          width: 36, height: 36, background: 'var(--accent-light)', borderRadius: 'var(--radius-sm)',
          display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--accent)',
          flexShrink: 0,
        }}>
          {icon}
        </div>
        <h3 style={{ margin: 0, fontSize: '1.0625rem' }}>{title}</h3>
      </div>
      {children}
    </div>
  );
}

function TagInput({
  tags, onChange, placeholder,
}: { tags: string[]; onChange: (t: string[]) => void; placeholder?: string }) {
  const [input, setInput] = useState('');

  function addTag(value: string) {
    const trimmed = value.trim();
    if (trimmed && !tags.includes(trimmed)) {
      onChange([...tags, trimmed]);
    }
    setInput('');
  }

  function handleKey(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addTag(input);
    } else if (e.key === 'Backspace' && !input && tags.length > 0) {
      onChange(tags.slice(0, -1));
    }
  }

  return (
    <div style={{
      display: 'flex', flexWrap: 'wrap', gap: 6, padding: '8px 10px',
      background: 'var(--surface)', border: '1.5px solid var(--border)',
      borderRadius: 'var(--radius-sm)', minHeight: 44, cursor: 'text',
      alignItems: 'center',
    }}
      onClick={(e) => (e.currentTarget.querySelector('input') as HTMLInputElement)?.focus()}
    >
      {tags.map(tag => (
        <span key={tag} style={{
          display: 'inline-flex', alignItems: 'center', gap: 4,
          background: 'var(--accent-light)', color: 'var(--accent)',
          borderRadius: 99, padding: '2px 10px', fontSize: '0.8125rem', fontWeight: 500,
        }}>
          {tag}
          <button
            type="button"
            onClick={() => onChange(tags.filter(t => t !== tag))}
            style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'inherit', padding: 0, display: 'flex' }}
            aria-label={`Remove ${tag}`}
          >
            <X size={12} />
          </button>
        </span>
      ))}
      <input
        value={input}
        onChange={e => setInput(e.target.value)}
        onKeyDown={handleKey}
        onBlur={() => { if (input.trim()) addTag(input); }}
        placeholder={tags.length === 0 ? placeholder : undefined}
        style={{
          flex: 1, minWidth: 80, border: 'none', outline: 'none',
          background: 'transparent', fontFamily: 'var(--font-body)',
          fontSize: '0.875rem', color: 'var(--text)', padding: '2px 4px',
        }}
      />
    </div>
  );
}

function Toggle({ checked, onChange, label }: {
  checked: boolean; onChange: (v: boolean) => void; label: string;
}) {
  return (
    <label style={{
      display: 'flex', alignItems: 'center', justifyContent: 'space-between',
      cursor: 'pointer', padding: '12px 0', borderBottom: '1px solid var(--border)',
    }}>
      <span style={{ fontSize: '0.9375rem', color: 'var(--text-2)', fontWeight: 500 }}>{label}</span>
      <div
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        style={{
          width: 44, height: 24,
          background: checked ? 'var(--accent)' : 'var(--border-2)',
          borderRadius: 99, position: 'relative',
          transition: 'background 0.2s',
          flexShrink: 0,
        }}
      >
        <div style={{
          position: 'absolute', top: 3, left: checked ? 23 : 3,
          width: 18, height: 18, borderRadius: '50%', background: '#fff',
          boxShadow: '0 1px 4px rgba(0,0,0,0.2)',
          transition: 'left 0.2s',
        }} />
      </div>
    </label>
  );
}

const selectStyle: React.CSSProperties = {
  padding: '9px 14px',
  fontFamily: 'var(--font-body)',
  fontSize: '0.9375rem',
  color: 'var(--text)',
  background: 'var(--surface)',
  border: '1.5px solid var(--border)',
  borderRadius: 'var(--radius-sm)',
  cursor: 'pointer',
  minHeight: 44,
  outline: 'none',
  width: '100%',
};

const inputStyle: React.CSSProperties = {
  ...selectStyle,
  width: '100%',
};

const SCHEDULE_OPTIONS = [
  { value: '0 */6 * * *', label: 'Every 6 hours' },
  { value: '0 9 * * *', label: 'Daily at 9 AM' },
  { value: '0 9 * * 1-5', label: 'Weekdays only at 9 AM' },
  { value: '0 */12 * * *', label: 'Every 12 hours' },
];

// ─── Main Settings Page ───────────────────────────────────────────────────────

export function SettingsPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [saveSuccess, setSaveSuccess] = useState('');
  const [saveError, setSaveError] = useState('');

  // Change password state
  const [cpForm, setCpForm] = useState({ current: '', next: '', confirm: '' });
  const [cpError, setCpError] = useState('');
  const [cpSuccess, setCpSuccess] = useState('');

  const { data: settings, isLoading, error } = useQuery({
    queryKey: ['settings'],
    queryFn: settingsApi.get,
  });

  // Local draft state
  const [draft, setDraft] = useState<Partial<UserSettings>>({});

  useEffect(() => {
    if (settings && Object.keys(draft).length === 0) {
      setDraft(settings);
    }
  }, [settings]);

  const mutation = useMutation({
    mutationFn: (data: Partial<UserSettings>) => settingsApi.update(data),
    onSuccess: () => {
      setSaveSuccess('Settings saved successfully!');
      setSaveError('');
      queryClient.invalidateQueries({ queryKey: ['settings'] });
      setTimeout(() => setSaveSuccess(''), 4000);
    },
    onError: (e: Error) => {
      setSaveError(e.message || 'Failed to save settings.');
      setSaveSuccess('');
    },
  });

  function handleSave() {
    mutation.mutate(draft);
  }

  function updateSearch(patch: Partial<UserSettings['search']>) {
    setDraft(d => ({ ...d, search: { ...(d.search ?? settings?.search ?? { titles: [], exclude_titles: [], locations: [], remote_only: false }), ...patch } }));
  }

  function updateNotifications(key: string, value: boolean) {
    setDraft(d => ({ ...d, notifications: { ...(d.notifications ?? settings?.notifications ?? {}), [key]: value } }));
  }

  if (isLoading) {
    return (
      <div style={{ padding: '36px 32px', maxWidth: 760, margin: '0 auto' }}>
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} style={{
            height: 160, background: 'var(--surface)',
            border: '1px solid var(--border)', borderRadius: 'var(--radius)',
            marginBottom: 20, animation: 'pulse 1.5s ease-in-out infinite',
            animationDelay: `${i * 0.1}s`,
          }} />
        ))}
        <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.5} }`}</style>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: '36px 32px', textAlign: 'center', paddingTop: 80 }}>
        <AlertCircle size={48} style={{ color: 'var(--danger)', marginBottom: 12 }} />
        <h3>Failed to load settings</h3>
        <p style={{ color: 'var(--muted)', marginBottom: 20 }}>
          {error instanceof Error ? error.message : 'An error occurred'}
        </p>
        <button onClick={() => queryClient.invalidateQueries({ queryKey: ['settings'] })} className="btn btn-secondary">
          <RefreshCw size={16} /> Retry
        </button>
      </div>
    );
  }

  const search = draft.search ?? settings?.search ?? { titles: [], exclude_titles: [], locations: [], remote_only: false };
  const notifications = draft.notifications ?? settings?.notifications ?? {};
  const mode = draft.submission_mode ?? settings?.submission_mode ?? 'review';
  const schedule = draft.schedule_cron ?? settings?.schedule_cron ?? '0 9 * * *';

  return (
    <div style={{ padding: '36px 32px', maxWidth: 760, margin: '0 auto' }} className="animate-in">
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', flexWrap: 'wrap', gap: 16, marginBottom: 28 }}>
        <div>
          <h1 style={{ marginBottom: 4 }}>Settings</h1>
          <p style={{ color: 'var(--muted)', fontSize: '0.9375rem' }}>
            Configure your job search preferences and agent behavior
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          {saveSuccess && (
            <span style={{ color: 'var(--success)', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: 5 }}>
              <CheckCircle2 size={15} />{saveSuccess}
            </span>
          )}
          {saveError && (
            <span style={{ color: 'var(--danger)', fontSize: '0.875rem', display: 'flex', alignItems: 'center', gap: 5 }}>
              <AlertCircle size={15} />{saveError}
            </span>
          )}
          <button
            onClick={handleSave}
            disabled={mutation.isPending}
            className="btn btn-primary"
          >
            {mutation.isPending
              ? <><Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} />Saving…</>
              : <><Check size={16} />Save Changes</>}
          </button>
        </div>
      </div>

      {/* ── Profile ── */}
      <SectionCard title="Profile" icon={<User size={18} />}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 12 }}>
          <div>
            <div style={{ fontWeight: 600, fontSize: '0.9375rem' }}>{user?.email}</div>
            <div style={{ color: 'var(--muted)', fontSize: '0.875rem', marginTop: 2 }}>
              Account email · {user?.role ?? 'user'}
            </div>
          </div>
          <a href="/onboarding" className="btn btn-secondary btn-sm" style={{ textDecoration: 'none' }}>
            <Upload size={15} />Re-upload Resume
          </a>
        </div>
      </SectionCard>

      {/* ── Search Preferences ── */}
      <SectionCard title="Search Preferences" icon={<Search size={18} />}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div className="form-group">
            <label>Target job titles</label>
            <TagInput
              tags={search.titles}
              onChange={v => updateSearch({ titles: v })}
              placeholder="e.g. Software Engineer, Frontend Developer…"
            />
            <span style={{ fontSize: '0.75rem', color: 'var(--muted)' }}>
              Press Enter or comma to add. The agent will source jobs matching these titles.
            </span>
          </div>

          <div className="form-group">
            <label>Excluded titles</label>
            <TagInput
              tags={search.exclude_titles}
              onChange={v => updateSearch({ exclude_titles: v })}
              placeholder="e.g. Manager, Director…"
            />
          </div>

          <div className="form-group">
            <label>Target locations</label>
            <TagInput
              tags={search.locations}
              onChange={v => updateSearch({ locations: v })}
              placeholder="e.g. San Francisco, New York…"
            />
          </div>

          <Toggle
            label="Remote only"
            checked={search.remote_only}
            onChange={v => updateSearch({ remote_only: v })}
          />
        </div>
      </SectionCard>

      {/* ── Submission Mode ── */}
      <SectionCard title="Submission Mode" icon={<Bot size={18} />}>
        <p style={{ color: 'var(--muted)', fontSize: '0.875rem', marginBottom: 16, lineHeight: 1.6 }}>
          Choose how the agent submits applications on your behalf.
        </p>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          {([
            {
              id: 'auto' as const,
              label: '⚡ Auto',
              desc: 'Agent applies automatically without waiting for your review.',
              badge: 'Fastest',
              badgeColor: 'var(--success)',
              badgeBg: 'var(--success-light)',
            },
            {
              id: 'review' as const,
              label: '👁 Review',
              desc: 'Agent queues applications for your approval before submitting.',
              badge: 'Recommended',
              badgeColor: 'var(--accent)',
              badgeBg: 'var(--accent-light)',
            },
          ] as const).map(opt => (
            <div
              key={opt.id}
              role="radio"
              aria-checked={mode === opt.id}
              onClick={() => setDraft(d => ({ ...d, submission_mode: opt.id }))}
              style={{
                border: `2px solid ${mode === opt.id ? 'var(--accent)' : 'var(--border)'}`,
                background: mode === opt.id ? 'var(--accent-light)' : 'var(--surface)',
                borderRadius: 'var(--radius)',
                padding: '16px 18px', cursor: 'pointer',
                transition: 'var(--transition-fast)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <div style={{ fontWeight: 700, fontSize: '0.9375rem', color: mode === opt.id ? 'var(--accent)' : 'var(--text)' }}>
                  {opt.label}
                </div>
                <span style={{
                  background: opt.badgeBg, color: opt.badgeColor,
                  borderRadius: 99, padding: '1px 8px', fontSize: '0.7rem', fontWeight: 700,
                }}>
                  {opt.badge}
                </span>
              </div>
              <p style={{ fontSize: '0.8125rem', color: 'var(--muted)', margin: 0, lineHeight: 1.5 }}>
                {opt.desc}
              </p>
              {mode === opt.id && (
                <div style={{ marginTop: 8, color: 'var(--accent)', fontSize: '0.8125rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 4 }}>
                  <Check size={13} />Selected
                </div>
              )}
            </div>
          ))}
        </div>
      </SectionCard>

      {/* ── Schedule ── */}
      <SectionCard title="Schedule" icon={<Calendar size={18} />}>
        <p style={{ color: 'var(--muted)', fontSize: '0.875rem', marginBottom: 14, lineHeight: 1.6 }}>
          How often should the agent run automatically?
        </p>
        <div style={{ position: 'relative' }}>
          <select
            value={schedule}
            onChange={e => setDraft(d => ({ ...d, schedule_cron: e.target.value }))}
            style={selectStyle}
          >
            {SCHEDULE_OPTIONS.map(o => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          <ChevronDown size={16} style={{
            position: 'absolute', right: 12, top: '50%', transform: 'translateY(-50%)',
            color: 'var(--muted)', pointerEvents: 'none',
          }} />
        </div>
        <div style={{ marginTop: 10, fontSize: '0.8125rem', color: 'var(--muted)' }}>
          Cron expression: <code style={{
            background: 'var(--surface-2)', padding: '1px 6px',
            borderRadius: 4, fontFamily: 'monospace',
          }}>{schedule}</code>
        </div>
      </SectionCard>

      {/* ── Notifications ── */}
      <SectionCard title="Notifications" icon={<Bell size={18} />}>
        {[
          ['on_submit', 'Application submitted'],
          ['on_review', 'Job needs your review'],
          ['on_run_complete', 'Run completed'],
          ['on_failure', 'Application failed'],
        ].map(([key, label]) => (
          <Toggle
            key={key}
            label={label}
            checked={notifications[key] ?? true}
            onChange={v => updateNotifications(key, v)}
          />
        ))}
      </SectionCard>

      {/* ── Account ── */}
      <SectionCard title="Account & Security" icon={<Shield size={18} />}>
        <div style={{ marginBottom: 20 }}>
          <div style={{ fontSize: '0.875rem', color: 'var(--muted)', marginBottom: 2 }}>Email</div>
          <div style={{ fontWeight: 600, color: 'var(--text)' }}>{user?.email}</div>
        </div>
        <hr className="divider" />
        <h4 style={{ marginBottom: 14, fontSize: '0.9375rem', display: 'flex', alignItems: 'center', gap: 8 }}>
          <Key size={15} />Change Password
        </h4>
        {cpSuccess && (
          <div style={{
            background: 'var(--success-light)', color: 'var(--success)',
            borderRadius: 'var(--radius-sm)', padding: '10px 14px',
            fontSize: '0.875rem', marginBottom: 14,
            display: 'flex', alignItems: 'center', gap: 6,
          }}>
            <CheckCircle2 size={14} />{cpSuccess}
          </div>
        )}
        {cpError && (
          <div style={{
            background: 'var(--danger-light)', color: 'var(--danger)',
            borderRadius: 'var(--radius-sm)', padding: '10px 14px',
            fontSize: '0.875rem', marginBottom: 14,
            display: 'flex', alignItems: 'center', gap: 6,
          }}>
            <AlertCircle size={14} />{cpError}
          </div>
        )}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {[
            { key: 'current', label: 'Current password', placeholder: 'Current password' },
            { key: 'next', label: 'New password', placeholder: 'Min. 8 characters' },
            { key: 'confirm', label: 'Confirm new password', placeholder: 'Repeat new password' },
          ].map(({ key, label, placeholder }) => (
            <div className="form-group" key={key}>
              <label>{label}</label>
              <input
                type="password"
                placeholder={placeholder}
                value={cpForm[key as keyof typeof cpForm]}
                onChange={e => setCpForm(f => ({ ...f, [key]: e.target.value }))}
                style={inputStyle}
                className="input"
              />
            </div>
          ))}
          <button
            type="button"
            className="btn btn-secondary"
            style={{ alignSelf: 'flex-start' }}
            onClick={() => {
              setCpError('');
              setCpSuccess('');
              if (!cpForm.current || !cpForm.next || !cpForm.confirm) {
                setCpError('All fields are required.');
                return;
              }
              if (cpForm.next.length < 8) {
                setCpError('New password must be at least 8 characters.');
                return;
              }
              if (cpForm.next !== cpForm.confirm) {
                setCpError('Passwords do not match.');
                return;
              }
              // Placeholder: actual API call would go here
              setCpSuccess('Password updated successfully!');
              setCpForm({ current: '', next: '', confirm: '' });
              setTimeout(() => setCpSuccess(''), 4000);
            }}
          >
            <Key size={15} />Update Password
          </button>
        </div>
      </SectionCard>

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
