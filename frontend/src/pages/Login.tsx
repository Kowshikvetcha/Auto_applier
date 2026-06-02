import { useState, FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../lib/auth';
import { Mail, Lock, Key, Eye, EyeOff, AlertCircle, Loader2 } from 'lucide-react';

type Tab = 'login' | 'signup';

export function LoginPage() {
  const [tab, setTab] = useState<Tab>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [inviteCode, setInviteCode] = useState('');
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const { login, signup } = useAuth();
  const navigate = useNavigate();

  function validate(): boolean {
    const errs: Record<string, string> = {};
    if (!email.trim()) errs.email = 'Email is required';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errs.email = 'Enter a valid email';
    if (!password) errs.password = 'Password is required';
    else if (password.length < 8) errs.password = 'Password must be at least 8 characters';
    if (tab === 'signup' && !inviteCode.trim()) errs.inviteCode = 'Invite code is required';
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError('');
    if (!validate()) return;
    setLoading(true);
    try {
      if (tab === 'login') {
        await login(email, password);
        navigate('/dashboard');
      } else {
        await signup(email, password, inviteCode);
        navigate('/onboarding');
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Something went wrong. Please try again.');
    } finally {
      setLoading(false);
    }
  }

  function switchTab(t: Tab) {
    setTab(t);
    setError('');
    setFieldErrors({});
  }

  const inputStyle = (field: string): React.CSSProperties => ({
    width: '100%',
    padding: '0.625rem 0.875rem 0.625rem 2.625rem',
    fontFamily: 'var(--font-body)',
    fontSize: '0.9375rem',
    color: 'var(--text)',
    background: 'var(--surface)',
    border: `1.5px solid ${fieldErrors[field] ? 'var(--danger)' : 'var(--border)'}`,
    borderRadius: 'var(--radius-sm)',
    transition: 'var(--transition-fast)',
    minHeight: 44,
    boxSizing: 'border-box',
    outline: 'none',
  });

  return (
    <div style={{
      minHeight: '100vh',
      background: 'var(--bg)',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '24px 16px',
      position: 'relative',
    }}>
      {/* Decorative background blobs */}
      <div style={{
        position: 'absolute', inset: 0, overflow: 'hidden', pointerEvents: 'none', zIndex: 0,
      }}>
        <div style={{
          position: 'absolute', width: 500, height: 500,
          background: 'radial-gradient(circle, rgba(15,118,110,0.08) 0%, transparent 70%)',
          top: '-100px', right: '-100px', borderRadius: '50%',
        }} />
        <div style={{
          position: 'absolute', width: 400, height: 400,
          background: 'radial-gradient(circle, rgba(15,118,110,0.05) 0%, transparent 70%)',
          bottom: '-80px', left: '-80px', borderRadius: '50%',
        }} />
      </div>

      {/* Card */}
      <div className="animate-in" style={{
        width: '100%', maxWidth: 440,
        background: 'var(--surface)',
        borderRadius: 'var(--radius-xl)',
        boxShadow: 'var(--shadow-lg)',
        border: '1px solid var(--border)',
        padding: '40px 40px 36px',
        position: 'relative', zIndex: 1,
      }}>
        {/* Wordmark */}
        <div style={{ textAlign: 'center', marginBottom: 32 }}>
          <div style={{
            fontFamily: 'var(--font-display)',
            fontSize: '2rem', fontWeight: 700,
            color: 'var(--text)', letterSpacing: '-0.03em',
            lineHeight: 1.1,
          }}>
            AutoApply
          </div>
          <div style={{ fontSize: '0.875rem', color: 'var(--muted)', marginTop: 4 }}>
            Your AI-powered job application agent
          </div>
        </div>

        {/* Tab switcher */}
        <div style={{
          display: 'flex',
          background: 'var(--surface-2)',
          borderRadius: 'var(--radius-sm)',
          padding: 3,
          marginBottom: 28,
          gap: 2,
        }}>
          {(['login', 'signup'] as Tab[]).map(t => (
            <button
              key={t}
              type="button"
              onClick={() => switchTab(t)}
              style={{
                flex: 1,
                padding: '8px 0',
                fontSize: '0.9375rem',
                fontWeight: 600,
                fontFamily: 'var(--font-body)',
                border: 'none',
                borderRadius: 'calc(var(--radius-sm) - 2px)',
                cursor: 'pointer',
                transition: 'var(--transition-fast)',
                background: tab === t ? 'var(--surface)' : 'transparent',
                color: tab === t ? 'var(--text)' : 'var(--muted)',
                boxShadow: tab === t ? 'var(--shadow-sm)' : 'none',
              }}
            >
              {t === 'login' ? 'Sign In' : 'Sign Up'}
            </button>
          ))}
        </div>

        {/* Error banner */}
        {error && (
          <div style={{
            display: 'flex', alignItems: 'center', gap: 8,
            background: 'var(--danger-light)', color: 'var(--danger)',
            border: '1px solid rgba(179,64,31,0.2)',
            borderRadius: 'var(--radius-sm)', padding: '10px 14px',
            fontSize: '0.875rem', marginBottom: 20,
          }}>
            <AlertCircle size={16} style={{ flexShrink: 0 }} />
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {/* Email */}
            <div className="form-group">
              <label htmlFor="email">Email address</label>
              <div style={{ position: 'relative' }}>
                <Mail size={16} style={{
                  position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)',
                  color: 'var(--muted-2)', pointerEvents: 'none',
                }} />
                <input
                  id="email" type="email" autoComplete="email"
                  value={email} onChange={e => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  style={inputStyle('email')}
                  onFocus={e => {
                    e.target.style.borderColor = 'var(--accent)';
                    e.target.style.boxShadow = '0 0 0 3px rgba(15,118,110,.12)';
                  }}
                  onBlur={e => {
                    e.target.style.borderColor = fieldErrors.email ? 'var(--danger)' : 'var(--border)';
                    e.target.style.boxShadow = 'none';
                  }}
                />
              </div>
              {fieldErrors.email && (
                <span className="error-msg"><AlertCircle size={12} />{fieldErrors.email}</span>
              )}
            </div>

            {/* Password */}
            <div className="form-group">
              <label htmlFor="password">Password</label>
              <div style={{ position: 'relative' }}>
                <Lock size={16} style={{
                  position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)',
                  color: 'var(--muted-2)', pointerEvents: 'none',
                }} />
                <input
                  id="password" type={showPass ? 'text' : 'password'}
                  autoComplete={tab === 'login' ? 'current-password' : 'new-password'}
                  value={password} onChange={e => setPassword(e.target.value)}
                  placeholder={tab === 'login' ? 'Your password' : 'Min. 8 characters'}
                  style={{ ...inputStyle('password'), paddingRight: '2.625rem' }}
                  onFocus={e => {
                    e.target.style.borderColor = 'var(--accent)';
                    e.target.style.boxShadow = '0 0 0 3px rgba(15,118,110,.12)';
                  }}
                  onBlur={e => {
                    e.target.style.borderColor = fieldErrors.password ? 'var(--danger)' : 'var(--border)';
                    e.target.style.boxShadow = 'none';
                  }}
                />
                <button
                  type="button"
                  onClick={() => setShowPass(!showPass)}
                  style={{
                    position: 'absolute', right: 12, top: '50%', transform: 'translateY(-50%)',
                    background: 'none', border: 'none', cursor: 'pointer',
                    color: 'var(--muted-2)', padding: 2, display: 'flex', alignItems: 'center',
                  }}
                  aria-label={showPass ? 'Hide password' : 'Show password'}
                >
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
              {fieldErrors.password && (
                <span className="error-msg"><AlertCircle size={12} />{fieldErrors.password}</span>
              )}
            </div>

            {/* Invite code — signup only */}
            {tab === 'signup' && (
              <div className="form-group">
                <label htmlFor="inviteCode">Invite code</label>
                <div style={{ position: 'relative' }}>
                  <Key size={16} style={{
                    position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)',
                    color: 'var(--muted-2)', pointerEvents: 'none',
                  }} />
                  <input
                    id="inviteCode" type="text" autoComplete="off"
                    value={inviteCode} onChange={e => setInviteCode(e.target.value)}
                    placeholder="XXXX-XXXX"
                    style={inputStyle('inviteCode')}
                    onFocus={e => {
                      e.target.style.borderColor = 'var(--accent)';
                      e.target.style.boxShadow = '0 0 0 3px rgba(15,118,110,.12)';
                    }}
                    onBlur={e => {
                      e.target.style.borderColor = fieldErrors.inviteCode ? 'var(--danger)' : 'var(--border)';
                      e.target.style.boxShadow = 'none';
                    }}
                  />
                </div>
                {fieldErrors.inviteCode && (
                  <span className="error-msg"><AlertCircle size={12} />{fieldErrors.inviteCode}</span>
                )}
              </div>
            )}

            {/* Submit */}
            <button
              type="submit"
              disabled={loading}
              className="btn btn-primary btn-lg"
              style={{ width: '100%', marginTop: 4, justifyContent: 'center' }}
            >
              {loading ? (
                <><Loader2 size={18} style={{ animation: 'spin 1s linear infinite' }} />
                  {tab === 'login' ? 'Signing in…' : 'Creating account…'}</>
              ) : (
                tab === 'login' ? 'Sign In' : 'Create Account'
              )}
            </button>
          </div>
        </form>

        {/* Footer */}
        <div style={{ textAlign: 'center', marginTop: 24, fontSize: '0.8125rem', color: 'var(--muted)' }}>
          {tab === 'login' ? (
            <>Don't have an account?{' '}
              <button
                type="button"
                onClick={() => switchTab('signup')}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--accent)', fontWeight: 600, fontFamily: 'inherit', fontSize: 'inherit', padding: 0 }}
              >
                Sign up
              </button>
            </>
          ) : (
            <>Already have an account?{' '}
              <button
                type="button"
                onClick={() => switchTab('login')}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--accent)', fontWeight: 600, fontFamily: 'inherit', fontSize: 'inherit', padding: 0 }}
              >
                Sign in
              </button>
            </>
          )}
        </div>
      </div>

      <p style={{ marginTop: 20, fontSize: '0.8rem', color: 'var(--muted-2)', zIndex: 1 }}>
        © 2026 AutoApply · Secure, cookie-authenticated session
      </p>

      <style>{`
        @keyframes spin { to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}
