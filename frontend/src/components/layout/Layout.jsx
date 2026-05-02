import { Outlet, useLocation } from 'react-router-dom'
import Navbar from './Navbar.jsx'
import Footer from './Footer.jsx'
import DisclaimerBanner from '../ui/DisclaimerBanner.jsx'
import AuthModal from '../auth/AuthModal.jsx'
import './Layout.css'

export default function Layout() {
  const location = useLocation()
  const isChat = location.pathname === '/chat'
  const isIntake = location.pathname === '/intake'
  const showDisclaimer = isChat || isIntake

  if (isChat) {
    return (
      <div className="flex flex-col h-[100dvh] w-full overflow-hidden bg-[#09090b]">
        {/* The Navbar/Header */}
        <div className="flex-none w-full">
          <Navbar />
          {showDisclaimer && <DisclaimerBanner />}
        </div>
        
        {/* Main Content Area */}
        <main className="flex-1 overflow-hidden w-full">
          <Outlet />
        </main>
        <AuthModal />
      </div>
    )
  }

  return (
    <div className="flex flex-col min-h-screen bg-[#09090b]">
      <div className="flex-none w-full">
        <Navbar />
        {showDisclaimer && <DisclaimerBanner />}
      </div>
      <main className="flex-1 w-full">
        <Outlet />
      </main>
      <Footer />
      <AuthModal />
    </div>
  )
}
