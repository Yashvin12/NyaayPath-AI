import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Scale, Menu, X, User } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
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
  const navigate = useNavigate()
  const { isAuthenticated, openAuthModal, user } = useAuth()

  const handleCtaClick = (e) => {
    if (!isAuthenticated) {
      e.preventDefault()
      openAuthModal()
    } else {
      // If authenticated, maybe they want to go to intake?
      // Actually, CTA is either "Profile" or "Get Help Now"
    }
  }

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
        {isAuthenticated ? (
          <Link to="/profile" className="navbar__cta flex items-center gap-2 px-4">
            <div className="w-6 h-6 rounded-full bg-white/20 flex items-center justify-center text-white">
              <User size={14} />
            </div>
            Profile
          </Link>
        ) : (
          <button onClick={openAuthModal} className="navbar__cta">
            Sign In / Sign Up
          </button>
        )}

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
              {isAuthenticated ? (
                <Link
                  to="/profile"
                  className="navbar__mobile-cta flex items-center justify-center gap-2"
                  onClick={() => setMobileOpen(false)}
                >
                  <User size={18} /> Profile
                </Link>
              ) : (
                <button
                  className="navbar__mobile-cta w-full"
                  onClick={() => {
                    setMobileOpen(false)
                    openAuthModal()
                  }}
                >
                  Sign In / Sign Up
                </button>
              )}
            </li>
          </ul>
        </div>
      )}
    </nav>
  )
}
