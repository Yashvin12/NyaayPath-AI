import { Outlet, useLocation } from 'react-router-dom'
import Navbar from './Navbar.jsx'
import Footer from './Footer.jsx'
import DisclaimerBanner from '../ui/DisclaimerBanner.jsx'
import './Layout.css'

export default function Layout() {
  const location = useLocation()
  const isChat = location.pathname === '/chat'
  const isIntake = location.pathname === '/intake'
  const showDisclaimer = isChat || isIntake

  return (
    <div className="layout">
      <Navbar />
      {showDisclaimer && <DisclaimerBanner />}
      <main className={`layout__main ${isChat ? 'layout__main--chat' : ''}`}>
        <Outlet />
      </main>
      {!isChat && <Footer />}
    </div>
  )
}
