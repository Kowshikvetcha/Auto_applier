import { useState } from 'react';
import { Search, Plus, X, Building2, Loader2 } from 'lucide-react';
import { settingsApi } from '../lib/api';

interface Company {
  name: string;
  source: string;
  board_token: string;
}

interface CompanyPickerProps {
  companies: Company[];
  onChange: (companies: Company[]) => void;
  broadSearch: boolean;
  onBroadSearchChange: (v: boolean) => void;
}

export function CompanyPicker({ companies, onChange, broadSearch, onBroadSearchChange }: CompanyPickerProps) {
  const [query, setQuery] = useState('');
  const [resolving, setResolving] = useState(false);
  const [resolveResult, setResolveResult] = useState<{ found: boolean; source: string | null; board_token: string | null; company: string } | null>(null);
  const [manualToken, setManualToken] = useState('');
  const [manualSource, setManualSource] = useState('greenhouse');
  const [showManual, setShowManual] = useState(false);

  async function handleSearch() {
    if (!query.trim()) return;
    setResolving(true);
    try {
      const result = await settingsApi.resolveCompany(query.trim());
      setResolveResult(result);
    } catch {
      setResolveResult({ found: false, source: null, board_token: null, company: query });
    } finally {
      setResolving(false);
    }
  }

  function addCompany(name: string, source: string, token: string) {
    if (companies.some((c) => c.board_token === token)) return;
    onChange([...companies, { name, source, board_token: token }]);
    setQuery('');
    setResolveResult(null);
    setManualToken('');
    setShowManual(false);
  }

  function removeCompany(token: string) {
    onChange(companies.filter((c) => c.board_token !== token));
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {/* Search box */}
      <div style={{ display: 'flex', gap: 8 }}>
        <div style={{ position: 'relative', flex: 1 }}>
          <Search size={16} style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', color: 'var(--muted)' }} />
          <input
            type="text"
            className="input"
            value={query}
            onChange={(e) => { setQuery(e.target.value); setResolveResult(null); }}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="Search company name…"
            style={{ paddingLeft: 36 }}
            aria-label="Search company"
          />
        </div>
        <button
          onClick={handleSearch}
          disabled={!query.trim() || resolving}
          className="btn btn-primary"
          id="company-search-btn"
        >
          {resolving ? <Loader2 size={16} className="spin" /> : 'Find'}
        </button>
      </div>

      {/* Resolve result */}
      {resolveResult && (
        <div style={{
          border: '1.5px solid var(--border)',
          borderRadius: 'var(--radius-sm)',
          padding: '12px 14px',
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          background: resolveResult.found ? 'var(--success-light)' : 'var(--surface-2)',
        }}>
          <Building2 size={20} color={resolveResult.found ? 'var(--success)' : 'var(--muted)'} />
          <div style={{ flex: 1 }}>
            <div style={{ fontWeight: 600 }}>{resolveResult.company}</div>
            {resolveResult.found ? (
              <div style={{ fontSize: '0.8125rem', color: 'var(--success)' }}>
                Found on {resolveResult.source} · token: {resolveResult.board_token}
              </div>
            ) : (
              <div style={{ fontSize: '0.8125rem', color: 'var(--muted)' }}>
                Not in our database — enter the board token manually
              </div>
            )}
          </div>
          {resolveResult.found ? (
            <button
              onClick={() => addCompany(resolveResult.company, resolveResult.source!, resolveResult.board_token!)}
              className="btn btn-primary btn-sm"
              id="company-add-found-btn"
            >
              <Plus size={14} /> Add
            </button>
          ) : (
            <button
              onClick={() => setShowManual(true)}
              className="btn btn-secondary btn-sm"
            >
              Add manually
            </button>
          )}
        </div>
      )}

      {/* Manual entry */}
      {showManual && (
        <div style={{
          border: '1.5px solid var(--border)',
          borderRadius: 'var(--radius-sm)',
          padding: '12px 14px',
          display: 'flex',
          flexDirection: 'column',
          gap: 8,
        }}>
          <div style={{ fontWeight: 600, fontSize: '0.875rem' }}>Add manually</div>
          <div style={{ display: 'flex', gap: 8 }}>
            <select
              className="input"
              value={manualSource}
              onChange={(e) => setManualSource(e.target.value)}
              style={{ maxWidth: 130 }}
              aria-label="ATS source"
            >
              <option value="greenhouse">Greenhouse</option>
              <option value="lever">Lever</option>
              <option value="ashby">Ashby</option>
            </select>
            <input
              className="input"
              placeholder="Board token (e.g. stripe)"
              value={manualToken}
              onChange={(e) => setManualToken(e.target.value)}
              aria-label="Board token"
            />
            <button
              onClick={() => addCompany(resolveResult?.company || query, manualSource, manualToken)}
              disabled={!manualToken.trim()}
              className="btn btn-primary btn-sm"
            >
              Add
            </button>
          </div>
        </div>
      )}

      {/* Added companies */}
      {companies.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {companies.map((c) => (
            <span key={c.board_token} style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 6,
              background: 'var(--surface)',
              border: '1px solid var(--border)',
              borderRadius: '99px',
              padding: '5px 12px 5px 10px',
              fontSize: '0.875rem',
              fontWeight: 500,
            }}>
              <Building2 size={13} color="var(--accent)" />
              {c.name}
              <span style={{ fontSize: '0.75rem', color: 'var(--muted)' }}>({c.source})</span>
              <button
                onClick={() => removeCompany(c.board_token)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--muted)', padding: 0, display: 'flex' }}
                aria-label={`Remove ${c.name}`}
              >
                <X size={13} />
              </button>
            </span>
          ))}
        </div>
      )}

      {/* Broad search toggle */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '14px 16px',
        background: 'var(--surface-2)',
        borderRadius: 'var(--radius-sm)',
        border: '1px solid var(--border)',
      }}>
        <div>
          <div style={{ fontWeight: 600, fontSize: '0.9375rem' }}>Also do a broad search across job boards</div>
          <div style={{ fontSize: '0.8125rem', color: 'var(--muted)', marginTop: 2 }}>
            Searches Adzuna — matches go to your review queue (never auto-applied)
          </div>
        </div>
        <label style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', cursor: 'pointer' }} aria-label="Broad search toggle">
          <input
            type="checkbox"
            checked={broadSearch}
            onChange={(e) => onBroadSearchChange(e.target.checked)}
            style={{ opacity: 0, width: 0, height: 0, position: 'absolute' }}
          />
          <div style={{
            width: 44, height: 24,
            background: broadSearch ? 'var(--accent)' : 'var(--border)',
            borderRadius: '99px',
            transition: 'background 0.2s',
            position: 'relative',
          }}>
            <div style={{
              position: 'absolute',
              top: 3, left: broadSearch ? 23 : 3,
              width: 18, height: 18,
              background: '#fff',
              borderRadius: '50%',
              transition: 'left 0.2s',
              boxShadow: '0 1px 3px rgba(0,0,0,.2)',
            }} />
          </div>
        </label>
      </div>

      <style>{`.spin { animation: spin 0.8s linear infinite; } @keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
