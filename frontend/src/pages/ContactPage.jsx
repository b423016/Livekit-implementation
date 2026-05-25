export default function ContactPage() {
  return (
    <div className="page page--contact">
      <section className="page__section">
        <h1>Contact</h1>
        <p className="lead">
          This is a visual-only contact form layout. We can wire it up later.
        </p>
      </section>

      <section className="page__section">
        <form className="contact-form" aria-label="Contact form">
          <div className="form-row">
            <label className="form-label" htmlFor="contact-name">Name</label>
            <input className="form-input" id="contact-name" type="text" placeholder="Your name" />
          </div>
          <div className="form-row">
            <label className="form-label" htmlFor="contact-email">Email</label>
            <input className="form-input" id="contact-email" type="email" placeholder="you@email.com" />
          </div>
          <div className="form-row">
            <label className="form-label" htmlFor="contact-topic">Topic</label>
            <input className="form-input" id="contact-topic" type="text" placeholder="Resume coaching" />
          </div>
          <div className="form-row">
            <label className="form-label" htmlFor="contact-message">Message</label>
            <textarea className="form-textarea" id="contact-message" rows="5" placeholder="Tell us what you need" />
          </div>
          <button className="btn btn--primary" type="button">Send message</button>
        </form>
      </section>
    </div>
  );
}
