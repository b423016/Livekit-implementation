import { useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight, FileText } from 'lucide-react';

// pdfjs-dist v3 ships its own worker
import * as pdfjsLib from 'pdfjs-dist';
import pdfjsWorker from 'pdfjs-dist/build/pdf.worker.min.js?url';
import 'pdfjs-dist/web/pdf_viewer.css';
pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;

export default function PdfViewer({ file, compiledPdfUrl, highlightedSection }) {
  const [numPages, setNumPages] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [pdfDoc, setPdfDoc] = useState(null);
  const canvasRef = useRef();
  const textLayerRef = useRef();
  const renderTaskRef = useRef(null);
  const source = compiledPdfUrl || file;

  useEffect(() => {
    if (!source) return;
    if (source instanceof File && !source.name.toLowerCase().endsWith('.pdf')) {
      console.warn("PdfViewer cannot render non-PDF files natively.");
      return;
    }
    
    let cancelled = false;

    const loadDoc = async () => {
      try {
        const data = source instanceof File
          ? { data: await source.arrayBuffer() }
          : { url: source };

        const doc = await pdfjsLib.getDocument(data).promise;
        if (cancelled) return;
        setPdfDoc(doc);
        setNumPages(doc.numPages);
        setCurrentPage(1);
      } catch (e) {
        console.error('PDF load error', e);
      }
    };

    loadDoc();
    return () => { cancelled = true; };
  }, [source]);

  // Render current page whenever pdfDoc or currentPage changes
  useEffect(() => {
    if (!pdfDoc || !canvasRef.current) return;
    let cancelled = false;

    const renderPage = async () => {
      if (renderTaskRef.current) {
        renderTaskRef.current.cancel();
      }

      try {
        const page = await pdfDoc.getPage(currentPage);
        if (cancelled) return;

        const viewport = page.getViewport({ scale: 1.4 });
        const canvas = canvasRef.current;
        canvas.height = viewport.height;
        canvas.width = viewport.width;

        const task = page.render({
          canvasContext: canvas.getContext('2d'),
          viewport,
        });
        renderTaskRef.current = task;
        await task.promise;

        if (cancelled) return;

        // Render text layer over the canvas
        const textContent = await page.getTextContent();
        const textLayerDiv = textLayerRef.current;
        if (textLayerDiv) {
          textLayerDiv.innerHTML = '';
          textLayerDiv.style.width = `${viewport.width}px`;
          textLayerDiv.style.height = `${viewport.height}px`;
          textLayerDiv.style.setProperty('--scale-factor', viewport.scale);
          
          await pdfjsLib.renderTextLayer({
            textContentSource: textContent,
            container: textLayerDiv,
            viewport: viewport,
            textDivs: []
          }).promise;
        }

      } catch (e) {
        if (e?.name !== 'RenderingCancelledException') console.error('Render error', e);
      }
    };

    renderPage();
    return () => { cancelled = true; };
  }, [pdfDoc, currentPage]);

  // Handle highlighting section
  useEffect(() => {
    if (!highlightedSection || !textLayerRef.current) return;

    const highlightTimer = setTimeout(() => {
      const spans = textLayerRef.current.querySelectorAll('span');
      let found = false;
      const targetText = highlightedSection.toLowerCase().replace(/[^a-z0-9]/g, '');

      spans.forEach(span => {
        span.classList.remove('glow-highlight');
      });

      if (!targetText) return;

      // First pass: try to find exact or contains match
      spans.forEach(span => {
        if (found) return;
        const spanText = span.textContent.toLowerCase().replace(/[^a-z0-9]/g, '');
        
        if (spanText && spanText.includes(targetText)) {
          span.classList.add('glow-highlight');
          span.scrollIntoView({ behavior: 'smooth', block: 'center' });
          found = true;
        }
      });

      // Second pass: if text layer split the word, check for a substantial prefix/suffix match
      if (!found) {
        spans.forEach(span => {
          if (found) return;
          const spanText = span.textContent.toLowerCase().replace(/[^a-z0-9]/g, '');
          
          if (spanText.length >= 4 && (targetText.startsWith(spanText) || targetText.endsWith(spanText))) {
            span.classList.add('glow-highlight');
            span.scrollIntoView({ behavior: 'smooth', block: 'center' });
            found = true;
          }
        });
      }
    }, 300); // Give text layer a moment to render

    return () => clearTimeout(highlightTimer);
  }, [highlightedSection, currentPage, pdfDoc]);

  if (!source) {
    return (
      <div className="pdf-empty">
        <FileText size={48} strokeWidth={1} style={{ color: 'var(--border-strong)' }} />
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
          Your resume will appear here
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
          Or compile LaTeX to preview →
        </p>
      </div>
    );
  }

  if (source instanceof File && !source.name.toLowerCase().endsWith('.pdf')) {
    return (
      <div className="pdf-empty">
        <FileText size={48} strokeWidth={1} style={{ color: 'var(--border-strong)' }} />
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
          {source.name} loaded.
        </p>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
          Non-PDF files cannot be previewed natively. Wait for the LaTeX rewrite to generate a PDF.
        </p>
      </div>
    );
  }

  return (
    <div className="pdf-viewer">
      {numPages > 1 && (
        <div className="pdf-controls">
          <button onClick={() => setCurrentPage(p => Math.max(1, p - 1))} disabled={currentPage === 1}>
            <ChevronLeft size={16} />
          </button>
          <span>Page {currentPage} / {numPages}</span>
          <button onClick={() => setCurrentPage(p => Math.min(numPages, p + 1))} disabled={currentPage === numPages}>
            <ChevronRight size={16} />
          </button>
        </div>
      )}
      <div className="pdf-canvas-wrapper" style={{ position: 'relative' }}>
        <canvas ref={canvasRef} />
        <div ref={textLayerRef} className="textLayer" style={{ position: 'absolute', top: 0, left: 0 }} />
      </div>
    </div>
  );
}
