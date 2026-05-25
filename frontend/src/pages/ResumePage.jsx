import { Link } from 'react-router-dom';

export default function ResumePage() {
  return (
    <div className="page page--resume">
      <section className="page__section">
        <h1>Resume coaching, simplified</h1>
        <p className="lead">
          We help you tighten structure, elevate impact, and keep your resume readable in seconds.
        </p>
        <Link className="btn btn--primary" to="/coach">Start Coaching</Link>
      </section>

      <section className="page__section">
        <div className="section__grid">
          <div className="card">
            <h3>Structure</h3>
            <p>Sharpen headings, hierarchy, and spacing for instant clarity.</p>
          </div>
          <div className="card">
            <h3>Story</h3>
            <p>Turn tasks into outcomes and define the narrative you want hiring teams to hear.</p>
          </div>
          <div className="card">
            <h3>Signal</h3>
            <p>Keep what matters, remove distractions, and highlight your strongest wins.</p>
          </div>
        </div>
      </section>

      <section className="page__section">
        <div className="section__split">
          <div>
            <h2>PDF preview with live edits</h2>
            <p>
              See every change in context. Iterate fast without losing the bigger picture.
            </p>
          </div>
          <div className="mini-panel">
            <p className="mini-panel__title">Typical session</p>
            <ul className="mini-list">
              <li>Upload resume</li>
              <li>Voice coaching prompts</li>
              <li>Edited summary and bullets</li>
              <li>Export updated PDF</li>
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
