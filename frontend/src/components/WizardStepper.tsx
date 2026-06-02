import { Check } from 'lucide-react';

interface Step {
  id: number;
  label: string;
  description: string;
}

interface WizardStepperProps {
  steps: Step[];
  currentStep: number;
}

export function WizardStepper({ steps, currentStep }: WizardStepperProps) {
  return (
    <div style={{ display: 'flex', alignItems: 'flex-start', gap: 0 }}>
      {steps.map((step, idx) => {
        const done = currentStep > step.id;
        const active = currentStep === step.id;
        const isLast = idx === steps.length - 1;

        return (
          <div key={step.id} style={{ display: 'flex', alignItems: 'flex-start', flex: isLast ? 0 : 1 }}>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
              {/* Circle */}
              <div style={{
                width: 32,
                height: 32,
                borderRadius: '50%',
                border: done ? 'none' : active ? '2px solid var(--accent)' : '2px solid var(--border)',
                background: done ? 'var(--accent)' : active ? 'var(--accent-light)' : 'var(--surface)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                transition: 'var(--transition)',
                flexShrink: 0,
              }}>
                {done ? (
                  <Check size={15} color="white" strokeWidth={2.5} />
                ) : (
                  <span style={{
                    fontSize: '0.8125rem',
                    fontWeight: 700,
                    color: active ? 'var(--accent)' : 'var(--muted)',
                  }}>
                    {step.id}
                  </span>
                )}
              </div>
              {/* Label — hide on small screens */}
              <span style={{
                fontSize: '0.75rem',
                fontWeight: active ? 600 : 400,
                color: active ? 'var(--text)' : done ? 'var(--accent)' : 'var(--muted)',
                whiteSpace: 'nowrap',
                textAlign: 'center',
                maxWidth: 80,
                lineHeight: 1.3,
              }} className="stepper-label">
                {step.label}
              </span>
            </div>
            {/* Connector line */}
            {!isLast && (
              <div style={{
                flex: 1,
                height: 2,
                background: done ? 'var(--accent)' : 'var(--border)',
                marginTop: 15,
                transition: 'background 0.3s',
              }} />
            )}
          </div>
        );
      })}
      <style>{`
        @media (max-width: 640px) { .stepper-label { display: none; } }
      `}</style>
    </div>
  );
}
