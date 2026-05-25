import { Link } from 'react-router-dom';

export default function HomePage() {
  return (
    <div className="page page--home">
      <section className="page__section hero">
        <p className="eyebrow">Sketch-pen coaching for modern resumes</p>
        <h1>Make your resume clear, confident, and interview-ready.</h1>
        <p className="lead">
          Upload a draft, talk with a real-time voice coach, and walk away with a sharper narrative.
        </p>
        <div className="hero__actions">
          <Link className="btn btn--primary" to="/coach">Start Coaching</Link>
          <Link className="btn btn--ghost" to="/resume">See Resume Guide</Link>
        </div>
      </section>

      <section className="page__section">
        <div className="section__grid">
          <div className="card">
            <h3>Upload and coach on one page</h3>
            <p>Drop your resume and jump straight into a live coaching loop.</p>
          </div>
          <div className="card">
            <h3>Voice-first insights</h3>
            <p>Get real-time prompts and edits while you explain your story.</p>
          </div>
          <div className="card">
            <h3>Sketch-driven clarity</h3>
            <p>We highlight focus areas with hand-drawn cues and clean structure.</p>
          </div>
        </div>
      </section>

      <section className="page__section">
        <div className="section__split">
          <div>
            <h2>Designed for focus, not fluff.</h2>
            <p>
              The interface blends sketch accents with soft depth so your content stays in control.
            </p>
          </div>
          <div className="mini-panel">
            <p className="mini-panel__title">What you get</p>
            <ul className="mini-list">
              <li>Instant coaching prompts</li>
              <li>Clean, structured feedback</li>
              <li>PDF preview alongside edits</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="page__section cta">
        <h2>Ready to upgrade your resume story?</h2>
        <Link className="btn btn--primary" to="/coach">Start Coaching</Link>
      </section>
    </div>
  );
}
