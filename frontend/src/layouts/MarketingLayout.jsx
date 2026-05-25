import { NavLink, Outlet } from 'react-router-dom';

const navLinkClass = ({ isActive }) => (isActive ? 'nav__link is-active' : 'nav__link');

export default function MarketingLayout() {
  return (
    <div className="site">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site__header">
        <div className="site__brand" aria-label="Brand">
          <span className="brand-mark">*</span>
          <span className="brand-name">Resume Coach AI</span>
        </div>

        <nav className="site__nav" aria-label="Primary">
          <NavLink to="/" end className={navLinkClass}>Home</NavLink>
          <NavLink to="/about" className={navLinkClass}>About</NavLink>
          <NavLink to="/resume" className={navLinkClass}>Resume</NavLink>
          <NavLink to="/voice-agents" className={navLinkClass}>Voice Agents</NavLink>
          <NavLink to="/contact" className={navLinkClass}>Contact</NavLink>
          <NavLink
            to="/coach"
            className={({ isActive }) => (isActive ? 'nav__link nav__cta is-active' : 'nav__link nav__cta')}
          >
            Start Coaching
          </NavLink>
        </nav>
      </header>

      <main className="site__main" id="main-content">
        <Outlet />
      </main>

      <footer className="site__footer">
        <div className="footer__row">
          <span className="footer__copy">Resume Coach AI. All rights reserved.</span>
          <div className="footer__links">
            <NavLink to="/about" className="footer__link">About</NavLink>
            <NavLink to="/contact" className="footer__link">Contact</NavLink>
            <NavLink to="/coach" className="footer__link">Coach</NavLink>
          </div>
        </div>
      </footer>
    </div>
  );
}
