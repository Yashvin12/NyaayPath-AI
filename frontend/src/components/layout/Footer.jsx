import { Link } from 'react-router-dom'
import { Scale, Heart } from 'lucide-react'
import { useLanguage } from '../../hooks/useLanguage'
import './Footer.css'

export default function Footer() {
  const { t } = useLanguage()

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
              {t('footer.tagline')}
            </p>
          </div>

          {/* Quick Links */}
          <div className="footer__col">
            <h4 className="footer__col-title">{t('footer.product')}</h4>
            <ul className="footer__col-links">
              <li><Link to="/chat">{t('nav.ai_chat')}</Link></li>
              <li><Link to="/intake">{t('nav.start_case')}</Link></li>
              <li><Link to="/dashboard">{t('nav.my_cases')}</Link></li>
              <li><Link to="/legal-gps">{t('nav.legal_gps')}</Link></li>
            </ul>
          </div>

          {/* Legal Resources */}
          <div className="footer__col">
            <h4 className="footer__col-title">{t('footer.resources')}</h4>
            <ul className="footer__col-links">
              <li><a href="https://edaakhil.nic.in" target="_blank" rel="noopener noreferrer">{t('footer.edaakhil_portal')}</a></li>
              <li><a href="https://ncdrc.nic.in" target="_blank" rel="noopener noreferrer">{t('footer.ncdrc')}</a></li>
              <li><a href="https://nalsa.gov.in" target="_blank" rel="noopener noreferrer">{t('footer.free_legal_aid')}</a></li>
              <li><a href="tel:15100" aria-label="Call NALSA helpline 15100">{t('footer.helpline')}</a></li>
            </ul>
          </div>

          {/* Legal */}
          <div className="footer__col">
            <h4 className="footer__col-title">{t('footer.legal')}</h4>
            <ul className="footer__col-links">
              <li><a href="#">{t('footer.privacy_policy')}</a></li>
              <li><a href="#">{t('footer.terms_of_service')}</a></li>
              <li><a href="#">{t('footer.disclaimer_link')}</a></li>
            </ul>
          </div>
        </div>

        {/* Bottom Bar */}
        <div className="footer__bottom">
          <p className="footer__disclaimer">
            {t('footer.disclaimer')}
          </p>
          <p className="footer__copyright">
            © {new Date().getFullYear()} {t('footer.copyright')}
          </p>
        </div>
      </div>
    </footer>
  )
}
