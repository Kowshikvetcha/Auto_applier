import { ReactNode, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Briefcase,
  ClipboardList,
  History,
  Settings,
  LogOut,
  Menu,
  X,
  Bell,
  ChevronRight,
} from 'lucide-react';
import { useAuth } from '../lib/auth';
import { useQuery } from '@tanstack/react-query';
import { runsApi } from '../lib/api';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/jobs', label: 'Job Matches', icon: Briefcase },
  { to: '/applications', label: 'Applications', icon: ClipboardList },
  { to: '/runs', label: 'Run History', icon: History },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function AppLayout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: stats } = useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: runsApi.dashboardStats,
    refetchInterval: 30000,
  });

  const reviewCount = stats?.awaiting_review ?? 0;

  async function handleLogout() {
    await logout();
    navigate('/login');
  }

  const NavLinks = () => (
    <nav aria-label="Main navigation">
      {navItems.map(({ to, label, icon: Icon }) => {
        const active = location.pathname.startsWith(to);
        return (
          <Link
            key={to}
            to={to}
            onClick={() => setMobileOpen(false)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              padding: '10px 14px',
              borderRadius: 'var(--radius-sm)',
              color: active ? 'var(--accent)' : 'var(--muted)',
              background: active ? 'var(--accent-light)' : 'transparent',
              fontWeight: active ? 600 : 400,
              fontSize: '0.9375rem',
              textDecoration: 'none',
              transition: 'var(--transition-fast)',
              marginBottom: 2,
              position: 'relative',
            }}
            aria-current={active ? 'page' : undefined}
          >
            <Icon size={18} />
            {label}
            {label === 'Applications' && reviewCount > 0 && (
              <span style={{
                marginLeft: 'auto',
                background: 'var(--accent)',
                color: '#fff',
                borderRadius: '99px',
                padding: '1px 7px',
                fontSize: '0.75rem',
                fontWeight: 700,
              }}>
                {reviewCount}
              </span>
            )}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: 'var(--bg)' }}>
      {/* Sidebar — desktop */}
      <aside
        style={{
          width: 240,
          background: 'var(--surface)',
          borderRight: '1px solid var(--border)',
          display: 'flex',
          flexDirection: 'column',
          position: 'fixed',
          top: 0,
          left: 0,
          height: '100vh',
          zIndex: 100,
          padding: '24px 16px',
        }}
        className="desktop-sidebar"
      >
        {/* Wordmark */}
        <div style={{ marginBottom: 32, paddingLeft: 4 }}>
          <span style={{
            fontFamily: 'var(--font-display)',
            fontSize: '1.375rem',
            fontWeight: 700,
            color: 'var(--text)',
            letterSpacing: '-0.02em',
          }}>
            AutoApply
          </span>
          <div style={{ fontSize: '0.75rem', color: 'var(--muted)', marginTop: 2 }}>
            Job Agent
          </div>
        </div>

        <NavLinks />

        <div style={{ marginTop: 'auto', borderTop: '1px solid var(--border)', paddingTop: 16 }}>
          <div style={{ fontSize: '0.8125rem', color: 'var(--muted)', marginBottom: 8, paddingLeft: 4 }}>
            {user?.email}
          </div>
          <button
            onClick={handleLogout}
            className="btn btn-ghost btn-sm"
            style={{ width: '100%', justifyContent: 'flex-start' }}
          >
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </aside>

      {/* Mobile header */}
      <header style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        height: 56,
        background: 'var(--surface)',
        borderBottom: '1px solid var(--border)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 16px',
        zIndex: 200,
      }} className="mobile-header">
        <span style={{ fontFamily: 'var(--font-display)', fontWeight: 700, fontSize: '1.2rem' }}>
          AutoApply
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {reviewCount > 0 && (
            <span className="badge badge-accent">{reviewCount} review</span>
          )}
          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="btn btn-ghost btn-sm"
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </header>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(28,26,23,0.4)',
            zIndex: 150,
          }}
          onClick={() => setMobileOpen(false)}
        >
          <div
            style={{
              position: 'absolute',
              top: 56,
              left: 0,
              width: 260,
              height: 'calc(100vh - 56px)',
              background: 'var(--surface)',
              padding: 16,
              display: 'flex',
              flexDirection: 'column',
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <NavLinks />
            <div style={{ marginTop: 'auto' }}>
              <button onClick={handleLogout} className="btn btn-ghost btn-sm" style={{ width: '100%' }}>
                <LogOut size={16} /> Sign out
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Main content */}
      <main style={{
        flex: 1,
        marginLeft: 240,
        minWidth: 0,
      }} className="main-content">
        {children}
      </main>

      <style>{`
        @media (max-width: 768px) {
          .desktop-sidebar { display: none !important; }
          .main-content { margin-left: 0 !important; margin-top: 56px; }
        }
        @media (min-width: 769px) {
          .mobile-header { display: none !important; }
        }
      `}</style>
    </div>
  );
}
