export default function AboutPage() {
  return (
    <div className="page page--about">
      <section className="page__section">
        <h1>About the studio</h1>
        <p className="lead">
          Resume Coach AI is built to make resume coaching feel human, focused, and fast.
        </p>
      </section>

      <section className="page__section">
        <div className="section__split">
          <div>
            <h2>Our point of view</h2>
            <p>
              Great resumes are clear stories, not crowded lists. We blend voice coaching with
              structured editing so your strengths show up with precision.
            </p>
          </div>
          <div>
            <h2>Why the sketch vibe</h2>
            <p>
              Hand-drawn cues help you see what matters without overwhelming the page.
            </p>
          </div>
        </div>
      </section>

      <section className="page__section">
        <div className="section__grid">
          <div className="card">
            <h3>Clarity first</h3>
            <p>Every note is practical and easy to act on.</p>
          </div>
          <div className="card">
            <h3>Respect your time</h3>
            <p>Short sessions, focused outcomes, fewer rewrites.</p>
          </div>
          <div className="card">
            <h3>Designed for confidence</h3>
            <p>You leave with a story you can speak in interviews.</p>
          </div>
        </div>
      </section>
    </div>
  );
}
