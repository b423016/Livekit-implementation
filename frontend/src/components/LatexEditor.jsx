import { useState, useRef } from 'react';
import { Editor, DiffEditor } from '@monaco-editor/react';
import { Play, Loader2, Lock, X } from 'lucide-react';

export default function LatexEditor({ value, originalValue, showDiff, onCloseDiff, onChange, readOnly, onCompiled }) {
  const [compileStatus, setCompileStatus] = useState('idle');
  const editorRef = useRef(null);

  const [compileError, setCompileError] = useState('');

  const compile = async () => {
    const src = (value || '').trim();
    if (!src) { setCompileStatus('error'); return; }
    setCompileStatus('compiling');
    setCompileError('');

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 15000); // 15s timeout

      const res = await fetch('https://latex.online/compile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ src, target: 'pdf' }),
        signal: controller.signal,
      });
      clearTimeout(timeoutId);

      if (!res.ok) throw new Error(`Compile failed (HTTP ${res.status}). The latex.online service may be down.`);
      const blob = await res.blob();
      if (blob.size < 100) throw new Error('Received an empty PDF. Check your LaTeX syntax.');
      const url = URL.createObjectURL(blob);
      onCompiled(url);
      setCompileStatus('success');
    } catch (e) {
      console.error('LaTeX compile error:', e);
      const msg = e.name === 'AbortError'
        ? 'Compile timed out. The latex.online service may be unavailable.'
        : (e.message || 'Unknown compile error.');
      setCompileError(msg);
      setCompileStatus('error');
    }
  };

  const statusLabel = {
    idle: '',
    compiling: 'Compiling...',
    success: 'Compiled',
    error: 'Compile failed',
  }[compileStatus];

  return (
    <div className="latex-editor">
      <div className="latex-toolbar">
        <button
          className="btn-compile"
          onClick={compile}
          disabled={compileStatus === 'compiling' || readOnly || !(value || '').trim()}
        >
          {compileStatus === 'compiling'
            ? <><Loader2 size={13} className="spin" /> Compiling</>
            : <><Play size={13} /> Compile PDF</>
          }
        </button>
        <span className={`compile-status ${compileStatus}`}>{statusLabel}</span>
      {compileStatus === 'error' && compileError && (
        <span style={{
          fontSize: '0.7rem',
          color: '#e05c5c',
          fontFamily: "'JetBrains Mono', monospace",
          marginLeft: '0.5rem',
          maxWidth: '260px',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap',
        }} title={compileError}>
          {compileError}
        </span>
      )}

        {showDiff && !readOnly && (
          <button
            className="btn-close-diff"
            onClick={onCloseDiff}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '0.4rem',
              marginLeft: 'auto',
              background: 'var(--accent)',
              color: '#fff',
              border: 'none',
              padding: '0.3rem 0.8rem',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '0.8rem',
              fontFamily: "'Inter', sans-serif",
            }}
          >
            <X size={13} /> Accept & Close Diff
          </button>
        )}

        {readOnly && (
          <span style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.3rem',
            marginLeft: 'auto',
            fontSize: '0.7rem',
            color: 'var(--accent-2)',
            fontFamily: "'JetBrains Mono', monospace",
          }}>
            <Lock size={11} /> AGENT WRITING
          </span>
        )}
      </div>

      <div style={{ flex: 1, overflow: 'hidden', position: 'relative' }}>
        {showDiff ? (
          <DiffEditor
            height="100%"
            language="latex"
            theme="vs-light"
            original={originalValue || ''}
            modified={value || ''}
            onMount={(editor) => { editorRef.current = editor.getModifiedEditor(); }}
            options={{
              renderSideBySide: false, // Inline diff
              readOnly: readOnly,
              fontSize: 13,
              fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
              lineHeight: 1.6,
              minimap: { enabled: false },
              scrollBeyondLastLine: false,
              renderLineHighlight: 'gutter',
              padding: { top: 16 },
              wordWrap: 'on',
              overviewRulerLanes: 0,
              scrollbar: { verticalScrollbarSize: 4 },
              cursorStyle: readOnly ? 'block' : 'line',
              cursorBlinking: readOnly ? 'solid' : 'blink',
            }}
          />
        ) : (
          <Editor
            height="100%"
            language="latex"
            theme="vs-light"
            value={value}
            onChange={(val) => {
              if (!readOnly) {
                onChange(val || '');
                setCompileStatus('idle');
              }
            }}
            onMount={(editor) => { editorRef.current = editor; }}
            options={{
              readOnly,
              fontSize: 13,
              fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
              lineHeight: 1.6,
              minimap: { enabled: false },
              scrollBeyondLastLine: false,
              renderLineHighlight: 'gutter',
              padding: { top: 16 },
              wordWrap: 'on',
              overviewRulerLanes: 0,
              scrollbar: { verticalScrollbarSize: 4 },
              cursorStyle: readOnly ? 'block' : 'line',
              cursorBlinking: readOnly ? 'solid' : 'blink',
            }}
          />
        )}

        {/* Frosted overlay when agent is writing */}
        {readOnly && (
          <div style={{
            position: 'absolute',
            inset: 0,
            background: 'rgba(247, 241, 232, 0.4)',
            backdropFilter: 'blur(1px)',
            pointerEvents: 'none',
            borderLeft: '2px solid var(--accent)',
          }} />
        )}
      </div>
    </div>
  );
}
