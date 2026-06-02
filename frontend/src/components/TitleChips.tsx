import { useState, KeyboardEvent } from 'react';
import { X, Plus } from 'lucide-react';

interface ChipsInputProps {
  label: string;
  placeholder: string;
  values: string[];
  onChange: (values: string[]) => void;
  hint?: string;
  id: string;
}

export function ChipsInput({ label, placeholder, values, onChange, hint, id }: ChipsInputProps) {
  const [input, setInput] = useState('');

  function add() {
    const val = input.trim();
    if (val && !values.includes(val)) {
      onChange([...values, val]);
    }
    setInput('');
  }

  function remove(v: string) {
    onChange(values.filter((x) => x !== v));
  }

  function onKey(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      add();
    } else if (e.key === 'Backspace' && !input && values.length) {
      remove(values[values.length - 1]);
    }
  }

  return (
    <div className="form-group">
      <label htmlFor={id}>{label}</label>
      <div style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: 6,
        border: '1.5px solid var(--border)',
        borderRadius: 'var(--radius-sm)',
        padding: '8px 10px',
        background: 'var(--surface)',
        minHeight: 44,
        cursor: 'text',
      }}
        onClick={() => document.getElementById(id)?.focus()}
      >
        {values.map((v) => (
          <span key={v} style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 4,
            background: 'var(--accent-light)',
            color: 'var(--accent)',
            borderRadius: '99px',
            padding: '3px 10px 3px 10px',
            fontSize: '0.875rem',
            fontWeight: 500,
          }}>
            {v}
            <button
              onClick={(e) => { e.stopPropagation(); remove(v); }}
              style={{
                background: 'none',
                border: 'none',
                cursor: 'pointer',
                color: 'var(--accent)',
                padding: 0,
                display: 'flex',
                alignItems: 'center',
              }}
              aria-label={`Remove ${v}`}
            >
              <X size={12} />
            </button>
          </span>
        ))}
        <input
          id={id}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKey}
          onBlur={add}
          placeholder={values.length ? '' : placeholder}
          style={{
            border: 'none',
            outline: 'none',
            flex: '1 1 120px',
            minWidth: 120,
            fontFamily: 'var(--font-body)',
            fontSize: '0.9375rem',
            background: 'transparent',
            color: 'var(--text)',
          }}
          aria-label={label}
        />
      </div>
      {hint && <p style={{ fontSize: '0.8125rem', color: 'var(--muted)' }}>{hint}</p>}
    </div>
  );
}
