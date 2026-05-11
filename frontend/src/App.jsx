import { Routes, Route } from 'react-router-dom'
import Layout from './components/layout/Layout.jsx'
import Landing from './pages/Landing.jsx'
import Chat from './pages/Chat.jsx'
import Intake from './pages/Intake.jsx'
import Dashboard from './pages/Dashboard.jsx'
import LegalGPS from './pages/LegalGPS.jsx'
import DocumentPreview from './pages/DocumentPreview.jsx'
import Profile from './pages/Profile.jsx'
import ProtectedRoute from './components/auth/ProtectedRoute.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'

function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Landing />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/intake" element={<Intake />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/profile" element={
            <ProtectedRoute>
              <Profile />
            </ProtectedRoute>
          } />
          <Route path="/legal-gps" element={<LegalGPS />} />
          <Route path="/legal-gps/:caseId" element={<LegalGPS />} />
          <Route path="/document/:docType" element={<DocumentPreview />} />
        </Route>
      </Routes>
    </ErrorBoundary>
  )
}

export default App
