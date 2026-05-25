import { useCallback, useEffect, useState } from 'react';
import UploadScreen from '../components/UploadScreen';
import PdfViewer from '../components/PdfViewer';
import LatexEditor from '../components/LatexEditor';
import VoiceOrb from '../components/VoiceOrb';
import { Loader2 } from 'lucide-react';

export default function CoachPage() {
  const [sessionData, setSessionData] = useState(null);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [compiledPdfUrl, setCompiledPdfUrl] = useState(null);
  const [isScanning, setIsScanning] = useState(false);
  const [highlightedSection, setHighlightedSection] = useState('');

  // Shared LaTeX state -- written by the LaTeX agent or the user
  const [latexContent, setLatexContent] = useState('');
  const [originalLatex, setOriginalLatex] = useState('');
  const [showDiff, setShowDiff] = useState(false);
  const [agentEditing, setAgentEditing] = useState(false);

  useEffect(() => {
    document.body.classList.add('is-coach');
    return () => document.body.classList.remove('is-coach');
  }, []);

  const handleSessionStarted = (data) => {
    const { file, ...rest } = data;
    setUploadedFile(file || null);
    setSessionData(rest);
    setLatexContent('');
    setOriginalLatex('');
    setShowDiff(false);
    setAgentEditing(false);
    setIsScanning(rest.status !== 'ready');
  };

  // Poll for READY status
  useEffect(() => {
    if (!sessionData || !isScanning) return;
    let isMounted = true;

    const intervalId = setInterval(async () => {
      try {
        const res = await fetch(`http://localhost:8000/session/${sessionData.session_id}/status`);
        if (res.ok) {
          const data = await res.json();
          if (data.status === 'ready' && isMounted) {
            setIsScanning(false);
          }
        }
      } catch (err) {
        console.error("Polling error:", err);
      }
    }, 1500);

    return () => {
      isMounted = false;
      clearInterval(intervalId);
    };
  }, [sessionData, isScanning]);

  const handleEndCall = () => {
    if (compiledPdfUrl) URL.revokeObjectURL(compiledPdfUrl);
    setSessionData(null);
    setUploadedFile(null);
    setCompiledPdfUrl(null);
    setLatexContent('');
    setOriginalLatex('');
    setShowDiff(false);
    setAgentEditing(false);
  };

  // Called by VoiceOrb when data channel messages arrive
  const handleLatexMessage = useCallback((type, text) => {
    if (type === 'latex_start') {
      setOriginalLatex((prevLatex) => {
        // Snapshot current content before clearing
        return prevLatex;
      });
      // Need a way to reliably grab current latexContent without adding it to deps
      // We can use setState callback for setLatexContent to get the old value
      setLatexContent((currentLatex) => {
        setOriginalLatex(currentLatex);
        return '';
      });
      setAgentEditing(true);
      setShowDiff(true);
    } else if (type === 'latex_chunk') {
      setLatexContent(prev => prev + text);
    } else if (type === 'latex_done' || type === 'latex_error') {
      setAgentEditing(false);
    }
  }, []);

  if (!sessionData) {
    return <UploadScreen onSessionStarted={handleSessionStarted} />;
  }

  return (
    <div className={`cockpit ${isScanning ? 'is-scanning' : ''}`}>
      {/* Left: PDF Viewer */}
      <div className={`panel panel--left ${isScanning ? 'hidden-panel' : ''}`}>
        <div className="panel__header">
          <span className="panel__header-dot" />
          Resume Preview
        </div>
        <div className="panel__body">
          <PdfViewer 
            file={uploadedFile} 
            compiledPdfUrl={compiledPdfUrl} 
            highlightedSection={highlightedSection}
          />
        </div>
      </div>

      {/* Right: LaTeX Editor */}
      <div className={`panel panel--right ${isScanning ? 'hidden-panel' : ''}`}>
        <div className="panel__header">
          <span
            className="panel__header-dot"
            style={{
              background: agentEditing ? 'var(--accent)' : 'var(--accent-2)',
              boxShadow: agentEditing ? '0 0 6px var(--accent)' : '0 0 6px var(--accent-2)',
            }}
          />
          LaTeX Editor
          {agentEditing && (
            <span style={{
              marginLeft: 'auto',
              fontSize: '0.7rem',
              color: 'var(--accent)',
              fontFamily: "'JetBrains Mono', monospace",
              animation: 'pulse 1.5s ease-in-out infinite',
              letterSpacing: '0.08em',
            }}>
              * AGENT WRITING...
            </span>
          )}
        </div>
        <div className="panel__body">
          <LatexEditor
            value={latexContent}
            originalValue={originalLatex}
            showDiff={showDiff}
            onCloseDiff={() => {
              setShowDiff(false);
              setOriginalLatex(latexContent);
            }}
            onChange={setLatexContent}
            readOnly={agentEditing}
            onCompiled={setCompiledPdfUrl}
          />
        </div>
      </div>

      {/* Center: Floating 3D Orb */}
      <VoiceOrb
        sessionData={sessionData}
        onEndCall={handleEndCall}
        onLatexMessage={handleLatexMessage}
        onUiSync={setHighlightedSection}
      />
      {isScanning && (
        <div className="scanning-overlay">
          <Loader2 className="spin scan-spinner" size={28} />
          <div className="scan-text">
            <h2>Scanning Document...</h2>
            <p>Extracting flaws and generating personalized coaching plan...</p>
          </div>
        </div>
      )}

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
      `}</style>
    </div>
  );
}
