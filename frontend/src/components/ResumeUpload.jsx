import { useState } from 'react';
import { FileText, Send, Loader2 } from 'lucide-react';

export default function ResumeUpload({ onSessionStarted }) {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (text.length < 50) {
      setError('Please paste at least 50 characters of your resume.');
      return;
    }
    
    setError('');
    setLoading(true);

    try {
      const response = await fetch('http://localhost:8000/upload-resume', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ resume_text: text }),
      });

      if (!response.ok) {
        throw new Error('Failed to start session');
      }

      const data = await response.json();
      onSessionStarted(data);
    } catch (err) {
      setError('Error connecting to server. Is the FastAPI backend running?');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <form className="upload-section" onSubmit={handleSubmit}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
        <FileText size={20} color="var(--accent)" />
        <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Paste Your Resume</h2>
      </div>
      
      <textarea
        placeholder="Paste the full text of your resume here... (minimum 50 characters)"
        value={text}
        onChange={(e) => setText(e.target.value)}
        disabled={loading}
      />
      
      {error && <p className="error-msg">{error}</p>}
      
      <button type="submit" disabled={loading || text.length < 50}>
        {loading ? (
          <>
            <Loader2 size={18} className="animate-spin" style={{ animation: 'spin 1s linear infinite' }} />
            Starting Session...
          </>
        ) : (
          <>
            <Send size={18} />
            Start Coaching Call
          </>
        )}
      </button>

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </form>
  );
}
