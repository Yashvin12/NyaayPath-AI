/**
 * LegalGPS — The main procedure tracking page.
 *
 * Data flow:
 *   1. Reads caseId from URL params (/legal-gps/:caseId)
 *   2. Fetches GET /api/procedure/{caseId}/tracking on mount
 *   3. Renders SummaryCard, ProgressBar, StepCards
 *   4. Each StepCard handles its own optimistic status toggle
 *      via POST /api/procedure/{caseId}/step
 */
import { useState, useEffect, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowLeft, MapPin, AlertCircle, Edit3 } from 'lucide-react'

import SummaryCard from '../components/legalgps/SummaryCard.jsx'
import ProgressBar from '../components/legalgps/ProgressBar.jsx'
import StepCard from '../components/legalgps/StepCard.jsx'
import EditCaseModal from '../components/case/EditCaseModal.jsx'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

// ---------------------------------------------------------------------------
// Data fetching
// ---------------------------------------------------------------------------
async function fetchTrackingData(caseId) {
  const token = localStorage.getItem('nyaaypath_token')
  const headers = token ? { 'Authorization': `Bearer ${token}` } : {}
  const res = await fetch(`${API_BASE}/api/procedure/${caseId}/tracking`, { headers })
  if (!res.ok) throw new Error(`Server returned ${res.status}`)
  return res.json()
}

// ---------------------------------------------------------------------------
// Loading skeleton
// ---------------------------------------------------------------------------
function Skeleton() {
  return (
    <div className="space-y-4 animate-pulse">
      <div className="h-36 bg-white/[0.03] rounded-2xl" />
      <div className="h-20 bg-white/[0.03] rounded-2xl" />
      {[1, 2, 3].map((i) => (
        <div key={i} className="h-16 bg-white/[0.02] rounded-2xl" />
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------
// Error state
// ---------------------------------------------------------------------------
function ErrorState({ message, caseId }) {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <div className="w-16 h-16 bg-red-500/10 rounded-full flex items-center justify-center mb-5 border border-red-500/20">
        <AlertCircle size={32} className="text-red-400" />
      </div>
      <h2 className="text-xl font-bold text-white mb-2">Could not load Legal GPS</h2>
      <p className="text-neutral-500 text-sm mb-6 max-w-sm">{message}</p>
      <Link
        to="/dashboard"
        className="text-sm font-bold text-orange-500 hover:text-orange-400 underline underline-offset-4 transition-colors"
      >
        ← Back to Dashboard
      </Link>
    </div>
  )
}

import { getCases, getCaseById } from '../services/api.js'

// ---------------------------------------------------------------------------
// Empty State / Case Selector
// ---------------------------------------------------------------------------
function CaseSelector() {
  const [cases, setCases] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getCases()
      .then(data => {
        setCases(data)
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-24">
        <div className="w-8 h-8 border-4 border-white/10 border-t-orange-500 rounded-full animate-spin" />
      </div>
    )
  }

  if (cases.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-24 text-center">
        <div className="w-16 h-16 bg-orange-500/10 rounded-full flex items-center justify-center mb-5 border border-orange-500/20">
          <MapPin size={32} className="text-orange-400" />
        </div>
        <h2 className="text-xl font-bold text-white mb-2">No Active Cases</h2>
        <p className="text-neutral-500 text-sm mb-6 max-w-sm">Please create a case to view your Legal GPS roadmap.</p>
        <Link to="/intake" className="bg-orange-500 hover:bg-orange-400 text-white font-bold py-3 px-6 rounded-full transition-colors shadow-[0_0_15px_rgba(249,115,22,0.3)]">
          Create Case
        </Link>
      </div>
    )
  }

  return (
    <div className="py-8">
      <div className="text-center mb-8">
        <h2 className="text-2xl font-bold text-white mb-2">Select a Case</h2>
        <p className="text-neutral-400 text-sm">Choose a case to track your procedure progress.</p>
      </div>
      <div className="space-y-4 max-w-xl mx-auto">
        {cases.map(c => (
          <Link key={c.id} to={`/legal-gps/${c.id}`} className="block bg-white/[0.02] border border-white/10 rounded-2xl p-6 hover:border-orange-500/40 hover:bg-white/[0.04] transition-all group">
            <div className="flex justify-between items-start">
              <div>
                <h3 className="text-lg font-bold text-white mb-1 group-hover:text-orange-400 transition-colors">{c.title}</h3>
                <p className="text-sm text-neutral-500">Created: {new Date(c.created_at || c.dateCreated).toLocaleDateString()}</p>
              </div>
              <span className="bg-white/5 border border-white/10 text-neutral-400 text-[10px] font-bold uppercase tracking-wider px-3 py-1 rounded-full group-hover:border-orange-500/30 group-hover:text-orange-400">
                View Roadmap
              </span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------
export default function LegalGPS() {
  const { caseId } = useParams()

  const [data, setData]         = useState(null)
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState(null)
  const [caseData, setCaseData] = useState(null)
  const [editOpen, setEditOpen] = useState(false)

  const load = useCallback(async () => {
    if (!caseId) {
      setLoading(false)
      return
    }
    setLoading(true)
    try {
      const result = await fetchTrackingData(caseId)
      setData(result)
      setError(null)
    } catch (err) {
      setError(err.message || 'Failed to load procedure data.')
    } finally {
      setLoading(false)
    }
  }, [caseId])

  // Load case object for pre-filling the Edit modal
  const fetchCaseData = useCallback(async () => {
    if (!caseId) return
    try {
      const c = await getCaseById(caseId)
      setCaseData(c)
    } catch (_) { /* non-critical */ }
  }, [caseId])

  useEffect(() => {
    load()
    fetchCaseData()
  }, [load, fetchCaseData])

  /**
   * Optimistic update: instantly change a step's status in local state,
   * then let the StepCard component call the API in the background.
   */
  const handleStatusChange = useCallback((stepNumber, newStatus) => {
    setData((prev) => {
      if (!prev) return prev
      const updatedSteps = prev.steps.map((s) =>
        s.step_number === stepNumber ? { ...s, status: newStatus } : s
      )
      const completed = updatedSteps.filter((s) => s.status === 'completed').length
      const total = updatedSteps.length
      const percentage = total > 0 ? Math.round((completed / total) * 100) : 0
      return {
        ...prev,
        steps: updatedSteps,
        progress: { ...prev.progress, completed_steps: completed, percentage },
      }
    })
  }, [])

  // After editing: refresh case data + re-fetch GPS tracking (recalculates jurisdiction)
  const handleEditSave = useCallback((updatedCase) => {
    setCaseData(updatedCase)
    setEditOpen(false)
    load()  // re-fetches /api/procedure/{caseId}/tracking with new claim_amount/location
  }, [load])

  // ── Render states ──
  const pageContent = () => {
    if (!caseId) return <CaseSelector />
    if (loading) return <Skeleton />
    if (error || !data) return <ErrorState message={error} caseId={caseId} />

    const { summary, case_assessment, notes, progress, progress_message, steps } = data

    return (
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="space-y-5"
      >
        {/* Summary Card */}
        <SummaryCard
          summary={summary}
          caseAssessment={case_assessment}
          notes={notes}
        />

        {/* Progress Bar */}
        <ProgressBar progress={progress} progressMessage={progress_message} />

        {/* Step List */}
        <div className="space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-widest text-neutral-500 px-1 pt-2">
            Your Action Steps
          </h2>
          {steps?.length > 0 ? (
            steps.map((step) => (
              <StepCard
                key={step.step_number}
                step={step}
                caseId={caseId}
                onStatusChange={handleStatusChange}
              />
            ))
          ) : (
            <p className="text-neutral-500 text-sm text-center py-8">
              No steps available for this case.
            </p>
          )}
        </div>
      </motion.div>
    )
  }

  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] text-neutral-200 font-sans relative overflow-hidden">
      {/* Ambient background glow */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[400px] bg-orange-500/[0.04] blur-[120px] rounded-full pointer-events-none" />

      <div className="relative z-10 max-w-3xl mx-auto px-4 sm:px-6 py-10">
        {/* ── Page Header ── */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-neutral-500 hover:text-neutral-300 transition-colors mb-3"
            >
              <ArrowLeft size={13} /> Dashboard
            </Link>
            <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
              Legal Roadmap
            </h1>
            {caseId && (
              <p className="text-neutral-500 text-sm mt-1 flex items-center gap-1.5">
                <MapPin size={13} />
                Case #{caseId}
              </p>
            )}
          </div>
          {/* Edit Case button — visible when a caseId is present */}
          {caseId && (
            <button
              id="gps-edit-case-btn"
              onClick={() => setEditOpen(true)}
              className="flex items-center gap-2 bg-white/[0.03] border border-white/10 px-4 py-2.5 rounded-full text-sm font-semibold text-neutral-400 hover:bg-orange-500/10 hover:border-orange-500/30 hover:text-orange-400 transition-all"
            >
              <Edit3 size={14} /> Edit Case
            </button>
          )}
        </div>

        {/* ── Main Content ── */}
        {pageContent()}

        {/* ── Edit Case Modal ── */}
        {editOpen && (
          <EditCaseModal
            caseData={caseData || { id: caseId }}
            onSave={handleEditSave}
            onClose={() => setEditOpen(false)}
          />
        )}
      </div>
    </div>
  )
}
