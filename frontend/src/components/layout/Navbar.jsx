import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Scale, Menu, X } from 'lucide-react'
import './Navbar.css'

const NAV_LINKS = [
  { to: '/', label: 'Home' },
  { to: '/chat', label: 'AI Chat' },
  { to: '/intake', label: 'Start Case' },
  { to: '/dashboard', label: 'My Cases' },
  { to: '/legal-gps', label: 'Legal GPS' },
]

export default function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()

  return (
    <nav className="navbar" role="navigation" aria-label="Main navigation">
      <div className="navbar__inner container">
        {/* Logo */}
        <Link to="/" className="navbar__logo" aria-label="NyaayPath home">
          <div className="navbar__logo-icon">
            <Scale size={22} aria-hidden="true" />
          </div>
          <span className="navbar__logo-text">
            <span className="navbar__logo-nyaay">Nyaay</span>Path
          </span>
        </Link>

        {/* Desktop Nav */}
        <ul className="navbar__links">
          {NAV_LINKS.map((link) => (
            <li key={link.to}>
              <Link
                to={link.to}
                className={`navbar__link ${location.pathname === link.to ? 'navbar__link--active' : ''}`}
              >
                {link.label}
              </Link>
            </li>
          ))}
        </ul>

        {/* CTA */}
        <Link to="/intake" className="navbar__cta">
          Get Help Now
        </Link>

        {/* Mobile Toggle */}
        <button
          className="navbar__toggle"
          onClick={() => setMobileOpen(!mobileOpen)}
          aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X size={24} /> : <Menu size={24} />}
        </button>
      </div>

      {/* Mobile Menu */}
      {mobileOpen && (
        <div className="navbar__mobile" role="menu">
          <ul className="navbar__mobile-links">
            {NAV_LINKS.map((link) => (
              <li key={link.to} role="menuitem">
                <Link
                  to={link.to}
                  className={`navbar__mobile-link ${location.pathname === link.to ? 'navbar__mobile-link--active' : ''}`}
                  onClick={() => setMobileOpen(false)}
                >
                  {link.label}
                </Link>
              </li>
            ))}
            <li role="menuitem">
              <Link
                to="/intake"
                className="navbar__mobile-cta"
                onClick={() => setMobileOpen(false)}
              >
                Get Help Now
              </Link>
            </li>
          </ul>
        </div>
      )}
    </nav>
  )
}
