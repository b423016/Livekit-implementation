import { useState, useRef, useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Upload, FileText, Loader2 } from 'lucide-react';

export default function UploadScreen({ onSessionStarted }) {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef();

  const acceptFile = useCallback((f) => {
    if (!f) return;
    const ok = f.name.endsWith('.pdf') || f.name.endsWith('.docx');
    if (!ok) { setError('Only .pdf or .docx files are supported.'); return; }
    setError('');
    setFile(f);
  }, []);

  const onDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    acceptFile(e.dataTransfer.files[0]);
  };

  const onInputChange = (e) => acceptFile(e.target.files[0]);

  const handleSubmit = async () => {
    if (!file) return;
    setLoading(true);
    setError('');

    try {
      const form = new FormData();
      form.append('file', file);

      const res = await fetch('http://localhost:8000/upload-resume/file', {
        method: 'POST',
        body: form,
      });

      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || 'Upload failed');
      }

      const data = await res.json();
      onSessionStarted({ ...data, file });
    } catch (err) {
      setError(err.message || 'Error connecting to server.');
    } finally {
      setLoading(false);
    }
  };

  const fmt = (bytes) => bytes < 1024 * 1024
    ? `${(bytes / 1024).toFixed(1)} KB`
    : `${(bytes / 1024 / 1024).toFixed(2)} MB`;

  return (
    <div className="upload-screen">
      <header className="coach-header">
        <Link className="coach-back" to="/">Back to home</Link>
        <div className="coach-brand">
          <span className="brand-mark">*</span>
          <span className="brand-name">Resume Coach AI</span>
        </div>
      </header>

      <div className="upload-shell">
        <div className="upload-intro">
          <p className="eyebrow">Coach mode</p>
          <h1>Upload your resume and start a live voice session.</h1>
          <p className="lead">
            Talk through your experience while the coach highlights what to sharpen.
          </p>
          <div className="tag-row">
            <span className="tag">PDF</span>
            <span className="tag">DOCX</span>
            <span className="tag">Live coaching</span>
          </div>
          <div className="sketch-note">Tip: Keep your strongest bullets ready to discuss.</div>
        </div>

        <div className="upload-card">
          <div
            className={`dropzone${dragOver ? ' drag-over' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={onDrop}
            onClick={() => !loading && inputRef.current.click()}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".pdf,.docx"
              style={{ display: 'none' }}
              onChange={onInputChange}
            />

            <div className="dropzone__icon">
              <Upload size={26} />
            </div>

            {file ? (
              <div className="dropzone__file-preview">
                <FileText size={16} />
                {file.name} · {fmt(file.size)}
              </div>
            ) : (
              <>
                <p className="dropzone__title">Drop your resume here</p>
                <p className="dropzone__sub">Supports .pdf and .docx. Click to browse.</p>
              </>
            )}
          </div>

          {error && <p className="upload-error">{error}</p>}

          <button
            className="btn btn--primary btn--wide"
            onClick={handleSubmit}
            disabled={!file || loading}
          >
            {loading ? (
              <span className="btn__loading">
                <Loader2 size={16} className="spin" />
                Analyzing...
              </span>
            ) : 'Start Coaching Session'}
          </button>

          <p className="upload-helper">Your file stays local until you begin the session.</p>
        </div>
      </div>
    </div>
  );
}
