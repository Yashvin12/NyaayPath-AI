import { Link } from 'react-router-dom'
import { Scale, Heart } from 'lucide-react'
import './Footer.css'

export default function Footer() {
  return (
    <footer className="footer">
      <div className="footer__inner container">
        <div className="footer__grid">
          {/* Brand */}
          <div className="footer__brand">
            <Link to="/" className="footer__logo" aria-label="NyaayPath home">
              <div className="footer__logo-icon">
                <Scale size={18} aria-hidden="true" />
              </div>
              <span className="footer__logo-text">
                <span className="footer__logo-nyaay">Nyaay</span>Path
              </span>
            </Link>
            <p className="footer__tagline">
              Making justice accessible for every Indian citizen. AI-powered legal guidance you can trust.
            </p>
          </div>

          {/* Quick Links */}
          <div className="footer__col">
            <h4 className="footer__col-title">Product</h4>
            <ul className="footer__col-links">
              <li><Link to="/chat">AI Chat</Link></li>
              <li><Link to="/intake">Start a Case</Link></li>
              <li><Link to="/dashboard">My Cases</Link></li>
              <li><Link to="/legal-gps">Legal GPS</Link></li>
            </ul>
          </div>

          {/* Legal Resources */}
          <div className="footer__col">
            <h4 className="footer__col-title">Resources</h4>
            <ul className="footer__col-links">
              <li><a href="https://edaakhil.nic.in" target="_blank" rel="noopener noreferrer">eDaakhil Portal</a></li>
              <li><a href="https://ncdrc.nic.in" target="_blank" rel="noopener noreferrer">NCDRC</a></li>
              <li><a href="https://nalsa.gov.in" target="_blank" rel="noopener noreferrer">Free Legal Aid (NALSA)</a></li>
              <li><a href="tel:15100" aria-label="Call NALSA helpline 15100">Helpline: 15100</a></li>
            </ul>
          </div>

          {/* Legal */}
          <div className="footer__col">
            <h4 className="footer__col-title">Legal</h4>
            <ul className="footer__col-links">
              <li><a href="#">Privacy Policy</a></li>
              <li><a href="#">Terms of Service</a></li>
              <li><a href="#">Disclaimer</a></li>
            </ul>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="footer__bottom">
          <p className="footer__disclaimer">
            ⚖️ NyaayPath provides legal information, not legal advice. Always consult a qualified advocate for advice specific to your situation.
          </p>
          <p className="footer__copyright">
            © {new Date().getFullYear()} NyaayPath. Made with{' '}
            <Heart size={14} className="footer__heart" aria-hidden="true" />{' '}
            for India.
          </p>
        </div>
      </div>
    </footer>
  )
}
