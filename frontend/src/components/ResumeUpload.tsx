import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, CheckCircle, AlertCircle, X } from 'lucide-react';

interface ResumeUploadProps {
  onParsed: (fileId: string, profile: unknown) => void;
  existingFileId?: string | null;
}

export function ResumeUpload({ onParsed, existingFileId }: ResumeUploadProps) {
  const [status, setStatus] = useState<'idle' | 'uploading' | 'parsing' | 'done' | 'error'>(
    existingFileId ? 'done' : 'idle'
  );
  const [error, setError] = useState('');
  const [fileName, setFileName] = useState('');

  const onDrop = useCallback(async (accepted: File[]) => {
    if (!accepted.length) return;
    const file = accepted[0];
    setFileName(file.name);
    setError('');
    setStatus('uploading');

    try {
      const { profileApi } = await import('../lib/api');
      setStatus('parsing');
      const result = await profileApi.uploadResume(file);
      setStatus('done');
      onParsed(result.file_id, result.profile);
    } catch (e: unknown) {
      setStatus('error');
      setError((e as Error).message || 'Upload failed');
    }
  }, [onParsed]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
    disabled: status === 'uploading' || status === 'parsing',
  });

  const baseStyle: React.CSSProperties = {
    border: `2px dashed ${isDragActive ? 'var(--accent)' : 'var(--border)'}`,
    borderRadius: 'var(--radius)',
    padding: '2.5rem',
    textAlign: 'center',
    cursor: status === 'uploading' || status === 'parsing' ? 'not-allowed' : 'pointer',
    background: isDragActive ? 'var(--accent-light)' : 'var(--surface)',
    transition: 'var(--transition)',
    outline: 'none',
  };

  if (status === 'done') {
    return (
      <div style={{
        border: '2px solid var(--success)',
        borderRadius: 'var(--radius)',
        padding: '1.5rem',
        background: 'var(--success-light)',
        display: 'flex',
        alignItems: 'center',
        gap: 12,
      }}>
        <CheckCircle color="var(--success)" size={28} />
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 600, color: 'var(--success)' }}>Resume uploaded!</div>
          <div style={{ fontSize: '0.875rem', color: 'var(--muted)' }}>{fileName || 'Your resume has been parsed'}</div>
        </div>
        <button
          onClick={() => setStatus('idle')}
          className="btn btn-ghost btn-sm"
          aria-label="Replace resume"
        >
          Replace
        </button>
      </div>
    );
  }

  return (
    <div>
      <div {...getRootProps()} style={baseStyle} role="button" tabIndex={0}>
        <input {...getInputProps()} aria-label="Upload resume" />

        {status === 'uploading' || status === 'parsing' ? (
          <div>
            <div style={{
              width: 48, height: 48,
              border: '3px solid var(--border)',
              borderTopColor: 'var(--accent)',
              borderRadius: '50%',
              animation: 'spin 0.8s linear infinite',
              margin: '0 auto 12px',
            }} />
            <p style={{ color: 'var(--accent)', fontWeight: 600 }}>
              {status === 'uploading' ? 'Uploading…' : 'Parsing your resume with AI…'}
            </p>
          </div>
        ) : (
          <div>
            <Upload
              size={40}
              color={isDragActive ? 'var(--accent)' : 'var(--muted)'}
              style={{ margin: '0 auto 12px', display: 'block' }}
            />
            <p style={{ fontWeight: 600, color: 'var(--text)', marginBottom: 4 }}>
              {isDragActive ? 'Drop it here!' : 'Drag & drop your resume'}
            </p>
            <p style={{ fontSize: '0.875rem', color: 'var(--muted)', marginBottom: 12 }}>
              or click to browse — PDF or DOCX, up to 10MB
            </p>
            <div style={{ display: 'flex', gap: 8, justifyContent: 'center' }}>
              <span className="badge badge-muted"><FileText size={11} /> PDF</span>
              <span className="badge badge-muted"><FileText size={11} /> DOCX</span>
            </div>
          </div>
        )}
      </div>

      {status === 'error' && (
        <div style={{
          marginTop: 8,
          display: 'flex',
          alignItems: 'center',
          gap: 6,
          color: 'var(--danger)',
          fontSize: '0.875rem',
        }}>
          <AlertCircle size={14} />
          {error}
        </div>
      )}

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
