import { Zap, Eye } from 'lucide-react';

interface SubmissionModeCardsProps {
  value: 'auto' | 'review';
  onChange: (mode: 'auto' | 'review') => void;
}

export function SubmissionModeCards({ value, onChange }: SubmissionModeCardsProps) {
  const options = [
    {
      id: 'auto',
      icon: Zap,
      title: 'Apply for me automatically',
      description: 'We\'ll submit applications on your behalf on supported job boards. You can always review results in your dashboard.',
      note: 'Sites like LinkedIn always go to your review queue regardless.',
    },
    {
      id: 'review',
      icon: Eye,
      title: 'Let me review each application first',
      description: 'We\'ll prepare tailored applications and notify you to review before anything is submitted.',
      note: 'Best for careful review of every application.',
    },
  ] as const;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
      {options.map(({ id, icon: Icon, title, description, note }) => {
        const selected = value === id;
        return (
          <button
            key={id}
            onClick={() => onChange(id)}
            style={{
              display: 'flex',
              alignItems: 'flex-start',
              gap: 16,
              padding: '20px',
              borderRadius: 'var(--radius)',
              border: `2px solid ${selected ? 'var(--accent)' : 'var(--border)'}`,
              background: selected ? 'var(--accent-light)' : 'var(--surface)',
              cursor: 'pointer',
              textAlign: 'left',
              transition: 'var(--transition)',
              width: '100%',
            }}
            id={`submission-mode-${id}`}
            aria-pressed={selected}
          >
            <div style={{
              width: 44,
              height: 44,
              borderRadius: 'var(--radius-sm)',
              background: selected ? 'var(--accent)' : 'var(--surface-2)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0,
              transition: 'var(--transition)',
            }}>
              <Icon size={20} color={selected ? '#fff' : 'var(--muted)'} />
            </div>
            <div>
              <div style={{
                fontWeight: 700,
                fontSize: '1rem',
                color: selected ? 'var(--accent)' : 'var(--text)',
                marginBottom: 4,
              }}>
                {title}
              </div>
              <div style={{ fontSize: '0.875rem', color: 'var(--muted)', marginBottom: 6, lineHeight: 1.5 }}>
                {description}
              </div>
              <div style={{ fontSize: '0.8125rem', color: selected ? 'var(--accent)' : 'var(--muted-2)', fontStyle: 'italic' }}>
                {note}
              </div>
            </div>
            {/* Radio indicator */}
            <div style={{
              marginLeft: 'auto',
              width: 20,
              height: 20,
              borderRadius: '50%',
              border: `2px solid ${selected ? 'var(--accent)' : 'var(--border)'}`,
              background: selected ? 'var(--accent)' : 'transparent',
              flexShrink: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}>
              {selected && <div style={{ width: 8, height: 8, borderRadius: '50%', background: '#fff' }} />}
            </div>
          </button>
        );
      })}
    </div>
  );
}
