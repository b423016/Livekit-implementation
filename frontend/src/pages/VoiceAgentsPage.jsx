import { Link } from 'react-router-dom';

export default function VoiceAgentsPage() {
  return (
    <div className="page page--voice">
      <section className="page__section">
        <h1>Voice agents that coach with context</h1>
        <p className="lead">
          Talk through your resume while the agent listens, responds, and highlights what to fix.
        </p>
        <Link className="btn btn--primary" to="/coach">Try the Voice Agent</Link>
      </section>

      <section className="page__section">
        <div className="section__grid">
          <div className="card">
            <h3>Real-time feedback</h3>
            <p>Get coaching moments the second you explain a bullet.</p>
          </div>
          <div className="card">
            <h3>Resume aware</h3>
            <p>The agent sees the same content you do, so guidance stays grounded.</p>
          </div>
          <div className="card">
            <h3>Calm, focused flow</h3>
            <p>No chaos, no noise, just structured prompts and next steps.</p>
          </div>
        </div>
      </section>

      <section className="page__section">
        <div className="section__split">
          <div>
            <h2>Designed for your voice</h2>
            <p>
              Speak naturally and let the system translate it into clear, confident writing.
            </p>
          </div>
          <div className="mini-panel">
            <p className="mini-panel__title">Agent cues</p>
            <ul className="mini-list">
              <li>Highlight outcomes</li>
              <li>Reduce wordiness</li>
              <li>Align with role goals</li>
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
