import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, CheckCircle, Globe, MapPin, User } from 'lucide-react';
import { WizardStepper } from '../components/WizardStepper';
import { ResumeUpload } from '../components/ResumeUpload';
import { ChipsInput } from '../components/TitleChips';
import { CompanyPicker } from '../components/CompanyPicker';
import { SubmissionModeCards } from '../components/SubmissionModeCards';
import { profileApi, settingsApi, ProfileData, UserSettings } from '../lib/api';
import { useAuth } from '../lib/auth';

const STEPS = [
  { id: 1, label: 'Resume', description: 'Upload your résumé' },
  { id: 2, label: 'Profile', description: 'Confirm your details' },
  { id: 3, label: 'Targets', description: 'Target roles & locations' },
  { id: 4, label: 'Sources', description: 'Where to search' },
  { id: 5, label: 'Answers', description: 'Application answers' },
  { id: 6, label: 'Mode', description: 'How we apply' },
];

const STORAGE_KEY = 'onboarding_draft';

interface Draft {
  step: number;
  profile?: Partial<ProfileData>;
  settings?: Partial<UserSettings>;
}

export function OnboardingPage() {
  const navigate = useNavigate();
  const { refreshUser } = useAuth();
  const [step, setStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  // Profile state
  const [profile, setProfile] = useState<Partial<ProfileData>>({
    full_name: '',
    contact: { email: '', phone: '', location: '', linkedin: '', github: '' },
    summary: '',
    skills: [],
    experience: [],
    education: [],
    certifications: [],
    resume_file_id: null,
  });

  // Settings state
  const [settings, setSettings] = useState<Partial<UserSettings>>({
    search: { titles: [], exclude_titles: [], locations: [], remote_only: false },
    sources: { companies: [], broad_search: false },
    standard_answers: {
      work_authorization: '',
      needs_sponsorship: false,
      salary_expectation: null,
      notice_period_days: 0,
      willing_to_relocate: false,
      eeo: {},
    },
    submission_mode: 'review',
    schedule_cron: '0 */6 * * *',
  });

  // Load draft from localStorage
  useEffect(() => {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      try {
        const draft: Draft = JSON.parse(raw);
        if (draft.step) setStep(draft.step);
        if (draft.profile) setProfile(draft.profile);
        if (draft.settings) setSettings(draft.settings);
      } catch { /* ignore */ }
    }
  }, []);

  // Autosave draft
  function saveDraft(nextStep?: number) {
    const draft: Draft = {
      step: nextStep ?? step,
      profile,
      settings,
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(draft));
  }

  function goNext() {
    saveDraft(step + 1);
    setStep((s) => s + 1);
    setError('');
  }

  function goBack() {
    saveDraft(step - 1);
    setStep((s) => s - 1);
    setError('');
  }

  async function handleFinish() {
    setSaving(true);
    setError('');
    try {
      // Save profile
      await profileApi.updateProfile({
        full_name: profile.full_name || '',
        contact: profile.contact as Record<string, string> || {},
        summary: profile.summary || '',
        skills: profile.skills || [],
        experience: profile.experience || [],
        education: profile.education || [],
        certifications: profile.certifications || [],
      });

      // Save settings
      await settingsApi.update(settings);

      // Mark onboarding complete + trigger first run
      await settingsApi.completeOnboarding();

      localStorage.removeItem(STORAGE_KEY);
      await refreshUser();
      navigate('/dashboard');
    } catch (e: unknown) {
      setError((e as Error).message || 'Something went wrong. Please try again.');
    } finally {
      setSaving(false);
    }
  }

  function onResumeParsed(fileId: string, parsedProfile: unknown) {
    const p = parsedProfile as ProfileData;
    setProfile((prev) => ({
      ...prev,
      ...p,
      resume_file_id: fileId,
    }));
    saveDraft();
    setTimeout(() => goNext(), 800);
  }

  const isLastStep = step === STEPS.length;

  return (
    <div style={{
      minHeight: '100vh',
      background: 'var(--bg)',
      display: 'flex',
      flexDirection: 'column',
    }}>
      {/* Header */}
      <header style={{
        padding: '24px 32px',
        borderBottom: '1px solid var(--border)',
        background: 'var(--surface)',
      }}>
        <div style={{ maxWidth: 760, margin: '0 auto' }}>
          <div style={{
            fontFamily: 'var(--font-display)',
            fontSize: '1.5rem',
            fontWeight: 700,
            color: 'var(--text)',
            marginBottom: 20,
          }}>
            AutoApply
          </div>
          <WizardStepper steps={STEPS} currentStep={step} />
        </div>
      </header>

      {/* Content */}
      <div style={{ flex: 1, padding: '40px 32px', maxWidth: 760, margin: '0 auto', width: '100%' }}>
        <div className="animate-in">
          <h2 style={{ marginBottom: 8 }}>{STEPS[step - 1]?.description}</h2>
          <p style={{ color: 'var(--muted)', marginBottom: 32, lineHeight: 1.6 }}>
            {getStepSubtitle(step)}
          </p>

          {/* Step content */}
          {step === 1 && (
            <ResumeUpload
              onParsed={onResumeParsed}
              existingFileId={profile.resume_file_id}
            />
          )}

          {step === 2 && <Step2Profile profile={profile} setProfile={setProfile} />}
          {step === 3 && <Step3Targets settings={settings} setSettings={setSettings} />}
          {step === 4 && <Step4Sources settings={settings} setSettings={setSettings} />}
          {step === 5 && <Step5Answers settings={settings} setSettings={setSettings} />}
          {step === 6 && (
            <SubmissionModeCards
              value={(settings.submission_mode as 'auto' | 'review') || 'review'}
              onChange={(mode) => setSettings((s) => ({ ...s, submission_mode: mode }))}
            />
          )}

          {error && (
            <div style={{
              marginTop: 16,
              padding: '12px 16px',
              background: 'var(--danger-light)',
              color: 'var(--danger)',
              borderRadius: 'var(--radius-sm)',
              fontSize: '0.875rem',
            }}>
              {error}
            </div>
          )}
        </div>
      </div>

      {/* Footer nav */}
      <div style={{
        borderTop: '1px solid var(--border)',
        background: 'var(--surface)',
        padding: '16px 32px',
      }}>
        <div style={{
          maxWidth: 760,
          margin: '0 auto',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}>
          <button
            onClick={goBack}
            disabled={step === 1}
            className="btn btn-secondary"
            style={{ visibility: step === 1 ? 'hidden' : 'visible' }}
          >
            <ArrowLeft size={16} /> Back
          </button>
          <span style={{ fontSize: '0.875rem', color: 'var(--muted)' }}>
            Step {step} of {STEPS.length}
          </span>
          {isLastStep ? (
            <button
              onClick={handleFinish}
              disabled={saving}
              className="btn btn-primary btn-lg"
              id="onboarding-finish-btn"
            >
              {saving ? (
                <>Saving…</>
              ) : (
                <><CheckCircle size={18} /> All set — start searching!</>
              )}
            </button>
          ) : step === 1 ? (
            // Step 1: manual "skip" if already parsed
            profile.resume_file_id ? (
              <button onClick={goNext} className="btn btn-primary">
                Continue <ArrowRight size={16} />
              </button>
            ) : (
              <button onClick={goNext} className="btn btn-secondary">
                Skip for now <ArrowRight size={16} />
              </button>
            )
          ) : (
            <button onClick={goNext} className="btn btn-primary" id="onboarding-next-btn">
              Continue <ArrowRight size={16} />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function getStepSubtitle(step: number): string {
  const subtitles: Record<number, string> = {
    1: "Drag and drop your CV — we'll extract your work history automatically using AI.",
    2: "Review the information we parsed. Fix anything that looks wrong — this is the source of truth for your applications.",
    3: "Tell us what kinds of roles you're looking for and where.",
    4: "Add companies you want to apply to. We'll search their job boards automatically.",
    5: "These answers will be used to fill out application forms on your behalf.",
    6: "Choose whether we submit automatically or put everything in a queue for you to approve.",
  };
  return subtitles[step] || '';
}

// ─── Step 2: Profile editor ────────────────────────────────────────────────

function Step2Profile({ profile, setProfile }: { profile: Partial<ProfileData>; setProfile: React.Dispatch<React.SetStateAction<Partial<ProfileData>>> }) {
  const contact = profile.contact || {};

  function updateContact(key: string, val: string) {
    setProfile((p) => ({ ...p, contact: { ...p.contact, [key]: val } }));
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="form-group">
        <label htmlFor="full-name">Full name</label>
        <input id="full-name" className="input" value={profile.full_name || ''} onChange={(e) => setProfile((p) => ({ ...p, full_name: e.target.value }))} placeholder="Jane Smith" />
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
        <div className="form-group">
          <label htmlFor="email-contact">Email</label>
          <input id="email-contact" className="input" type="email" value={contact.email || ''} onChange={(e) => updateContact('email', e.target.value)} />
        </div>
        <div className="form-group">
          <label htmlFor="phone-contact">Phone</label>
          <input id="phone-contact" className="input" type="tel" value={contact.phone || ''} onChange={(e) => updateContact('phone', e.target.value)} />
        </div>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
        <div className="form-group">
          <label htmlFor="location-contact">Location</label>
          <input id="location-contact" className="input" value={contact.location || ''} onChange={(e) => updateContact('location', e.target.value)} placeholder="London, UK" />
        </div>
        <div className="form-group">
          <label htmlFor="linkedin-contact">LinkedIn URL</label>
          <input id="linkedin-contact" className="input" value={contact.linkedin || ''} onChange={(e) => updateContact('linkedin', e.target.value)} placeholder="linkedin.com/in/..." />
        </div>
      </div>
      <div className="form-group">
        <label htmlFor="summary-field">Professional summary</label>
        <textarea id="summary-field" className="input" value={profile.summary || ''} onChange={(e) => setProfile((p) => ({ ...p, summary: e.target.value }))} rows={4} />
      </div>
      <ChipsInput
        id="skills-field"
        label="Skills"
        placeholder="Add a skill and press Enter…"
        values={profile.skills || []}
        onChange={(skills) => setProfile((p) => ({ ...p, skills }))}
        hint="Type a skill and press Enter or comma to add."
      />
    </div>
  );
}

// ─── Step 3: Targets ──────────────────────────────────────────────────────

function Step3Targets({ settings, setSettings }: { settings: Partial<UserSettings>; setSettings: React.Dispatch<React.SetStateAction<Partial<UserSettings>>> }) {
  const search = settings.search || { titles: [], exclude_titles: [], locations: [], remote_only: false };

  function updateSearch(patch: Partial<typeof search>) {
    setSettings((s) => ({ ...s, search: { ...search, ...patch } }));
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <ChipsInput
        id="target-titles"
        label="Job titles you're targeting"
        placeholder="e.g. Software Engineer…"
        values={search.titles}
        onChange={(titles) => updateSearch({ titles })}
        hint="Add each title and press Enter. Leave empty to match all titles."
      />
      <ChipsInput
        id="exclude-titles"
        label="Titles to exclude"
        placeholder="e.g. Manager…"
        values={search.exclude_titles}
        onChange={(exclude_titles) => updateSearch({ exclude_titles })}
        hint="Jobs with these words in the title will be skipped."
      />
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '14px 16px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
        <Globe size={20} color="var(--accent)" />
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600 }}>Remote only</div>
          <div style={{ fontSize: '0.8125rem', color: 'var(--muted)' }}>Only show fully remote roles</div>
        </div>
        <label style={{ position: 'relative', display: 'inline-flex', alignItems: 'center', cursor: 'pointer' }} aria-label="Remote only toggle">
          <input type="checkbox" checked={search.remote_only} onChange={(e) => updateSearch({ remote_only: e.target.checked })} style={{ opacity: 0, width: 0, height: 0, position: 'absolute' }} />
          <div style={{ width: 44, height: 24, background: search.remote_only ? 'var(--accent)' : 'var(--border)', borderRadius: '99px', transition: 'background 0.2s', position: 'relative' }}>
            <div style={{ position: 'absolute', top: 3, left: search.remote_only ? 23 : 3, width: 18, height: 18, background: '#fff', borderRadius: '50%', transition: 'left 0.2s', boxShadow: '0 1px 3px rgba(0,0,0,.2)' }} />
          </div>
        </label>
      </div>
      {!search.remote_only && (
        <ChipsInput
          id="locations"
          label="Preferred locations"
          placeholder="e.g. London…"
          values={search.locations}
          onChange={(locations) => updateSearch({ locations })}
          hint="Add locations and press Enter. Leave empty to match all locations."
        />
      )}
    </div>
  );
}

// ─── Step 4: Sources ──────────────────────────────────────────────────────

function Step4Sources({ settings, setSettings }: { settings: Partial<UserSettings>; setSettings: React.Dispatch<React.SetStateAction<Partial<UserSettings>>> }) {
  const sources = settings.sources || { companies: [], broad_search: false };

  return (
    <CompanyPicker
      companies={sources.companies || []}
      onChange={(companies) => setSettings((s) => ({ ...s, sources: { ...sources, companies } }))}
      broadSearch={sources.broad_search || false}
      onBroadSearchChange={(broad_search) => setSettings((s) => ({ ...s, sources: { ...sources, broad_search } }))}
    />
  );
}

// ─── Step 5: Application answers ──────────────────────────────────────────

function Step5Answers({ settings, setSettings }: { settings: Partial<UserSettings>; setSettings: React.Dispatch<React.SetStateAction<Partial<UserSettings>>> }) {
  const answers = settings.standard_answers || {
    work_authorization: '',
    needs_sponsorship: false,
    salary_expectation: null,
    notice_period_days: 0,
    willing_to_relocate: false,
    eeo: {},
  };

  function update(key: string, val: unknown) {
    setSettings((s) => ({ ...s, standard_answers: { ...answers, [key]: val } }));
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
      <div className="form-group">
        <label htmlFor="work-auth">Authorised to work in</label>
        <input id="work-auth" className="input" value={answers.work_authorization} onChange={(e) => update('work_authorization', e.target.value)} placeholder="e.g. United Kingdom, European Union" />
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
        <div>
          <div style={{ fontWeight: 600 }}>Require visa sponsorship?</div>
          <div style={{ fontSize: '0.8125rem', color: 'var(--muted)' }}>Do you need sponsorship to work?</div>
        </div>
        <select className="input" style={{ width: 100 }} value={answers.needs_sponsorship ? 'yes' : 'no'} onChange={(e) => update('needs_sponsorship', e.target.value === 'yes')} aria-label="Visa sponsorship">
          <option value="no">No</option>
          <option value="yes">Yes</option>
        </select>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
        <div className="form-group">
          <label htmlFor="salary-exp">Salary expectation (annual)</label>
          <input id="salary-exp" className="input" type="number" value={answers.salary_expectation || ''} onChange={(e) => update('salary_expectation', e.target.value ? Number(e.target.value) : null)} placeholder="e.g. 80000" />
        </div>
        <div className="form-group">
          <label htmlFor="notice-period">Notice period (days)</label>
          <input id="notice-period" className="input" type="number" min={0} value={answers.notice_period_days} onChange={(e) => update('notice_period_days', Number(e.target.value))} />
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 16px', background: 'var(--surface-2)', borderRadius: 'var(--radius-sm)', border: '1px solid var(--border)' }}>
        <div>
          <div style={{ fontWeight: 600 }}>Willing to relocate?</div>
        </div>
        <select className="input" style={{ width: 100 }} value={answers.willing_to_relocate ? 'yes' : 'no'} onChange={(e) => update('willing_to_relocate', e.target.value === 'yes')} aria-label="Relocation">
          <option value="no">No</option>
          <option value="yes">Yes</option>
        </select>
      </div>
    </div>
  );
}
