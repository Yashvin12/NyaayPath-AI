import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowLeft, Download, CheckCircle2, FileText, Scale,
  AlertCircle, Loader2, ChevronDown, ChevronUp, Gavel, BookOpen,
  ClipboardList, MessageSquare, MapPin, Paperclip, List, UserCheck,
  ShieldAlert, Edit3,
} from 'lucide-react'
import EditCaseModal from '../components/case/EditCaseModal'
import { getCaseById } from '../services/api'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const getAuthHeader = () => {
  const token = localStorage.getItem('nyaaypath_token')
  return token ? { 'Authorization': `Bearer ${token}` } : {}
}

// ---------------------------------------------------------------------------
// Section accordion component
// ---------------------------------------------------------------------------
function Section({ icon: Icon, title, badge, children, defaultOpen = true, accent = 'orange' }) {
  const [open, setOpen] = useState(defaultOpen)
  const accentMap = {
    orange: 'text-orange-400 border-orange-500/30 bg-orange-500/5',
    blue:   'text-blue-400 border-blue-500/30 bg-blue-500/5',
    teal:   'text-teal-400 border-teal-500/30 bg-teal-500/5',
    purple: 'text-purple-400 border-purple-500/30 bg-purple-500/5',
    amber:  'text-amber-400 border-amber-500/30 bg-amber-500/5',
    rose:   'text-rose-400 border-rose-500/30 bg-rose-500/5',
    green:  'text-green-400 border-green-500/30 bg-green-500/5',
    indigo: 'text-indigo-400 border-indigo-500/30 bg-indigo-500/5',
  }
  const cls = accentMap[accent] || accentMap.orange

  return (
    <div className="border border-white/[0.07] rounded-2xl overflow-hidden mb-3">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex justify-between items-center px-6 py-4 bg-white/[0.02] hover:bg-white/[0.04] transition-colors text-left group"
      >
        <span className="flex items-center gap-3">
          {Icon && (
            <span className={`w-7 h-7 rounded-lg flex items-center justify-center border ${cls}`}>
              <Icon size={13} />
            </span>
          )}
          <span className="text-xs font-bold uppercase tracking-widest text-neutral-300">{title}</span>
          {badge && (
            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-white/5 text-neutral-500 border border-white/10">
              {badge}
            </span>
          )}
        </span>
        <span className="text-neutral-600 group-hover:text-neutral-400 transition-colors">
          {open ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
        </span>
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.22, ease: 'easeInOut' }}
            className="overflow-hidden"
          >
            <div className="px-6 py-5 text-neutral-300 text-sm leading-relaxed border-t border-white/[0.05]">
              {children}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

function PartiesCard({ complainant, oppositeParty }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      <div className="bg-teal-500/[0.04] border border-teal-500/20 rounded-xl p-4">
        <p className="text-[10px] font-bold uppercase tracking-widest text-teal-500 mb-2">Complainant</p>
        <p className="text-white font-semibold text-base">{complainant}</p>
        <p className="text-teal-500/60 text-xs mt-1 font-medium">Hereinafter referred to as "Complainant"</p>
      </div>
      <div className="bg-rose-500/[0.04] border border-rose-500/20 rounded-xl p-4">
        <p className="text-[10px] font-bold uppercase tracking-widest text-rose-500 mb-2">Opposite Party</p>
        <p className="text-white font-semibold text-base">{oppositeParty}</p>
        <p className="text-rose-500/60 text-xs mt-1 font-medium">Hereinafter referred to as "Opposite Party"</p>
      </div>
    </div>
  )
}

function PrayerList({ items }) {
  return (
    <ol className="space-y-3">
      {items.map((item, i) => (
        <li key={i} className="flex gap-3">
          <span className="flex-shrink-0 w-6 h-6 rounded-full bg-orange-500/10 border border-orange-500/30 text-orange-400 text-[10px] font-black flex items-center justify-center mt-0.5">
            {i + 1}
          </span>
          <p className="text-neutral-300 leading-relaxed">{item}</p>
        </li>
      ))}
    </ol>
  )
}

function AnnexureList({ items }) {
  return (
    <ul className="space-y-2">
      {items.map((item, i) => (
        <li key={i} className="flex items-start gap-3">
          <span className="flex-shrink-0 mt-0.5"><Paperclip size={13} className="text-amber-400" /></span>
          <p className="text-neutral-300">{item}</p>
        </li>
      ))}
    </ul>
  )
}

function VerificationBox({ text }) {
  return (
    <div className="bg-green-500/[0.04] border border-green-500/20 rounded-xl p-5">
      <p className="text-neutral-300 leading-relaxed italic">{text}</p>
      <div className="mt-5 pt-4 border-t border-white/[0.06] grid grid-cols-2 gap-6">
        <div>
          <div className="h-px bg-white/10 mb-2" />
          <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-600">Signature of Complainant</p>
        </div>
        <div>
          <div className="h-px bg-white/10 mb-2" />
          <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-600">Date &amp; Place</p>
        </div>
      </div>
    </div>
  )
}

function LoadingState({ label = 'Drafting your legal complaint…' }) {
  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] flex items-center justify-center">
      <div className="text-center">
        <div className="relative w-20 h-20 mx-auto mb-6">
          <div className="absolute inset-0 rounded-full bg-orange-500/10 border border-orange-500/20 animate-pulse" />
          <div className="absolute inset-0 flex items-center justify-center">
            <Gavel size={32} className="text-orange-400 animate-bounce" />
          </div>
        </div>
        <p className="text-neutral-300 font-semibold text-lg">{label}</p>
        <p className="text-neutral-600 text-sm mt-2 max-w-xs mx-auto">
          Our AI advocate is constructing a formal complaint under the Consumer Protection Act, 2019.
        </p>
        <div className="mt-6 flex items-center justify-center gap-2">
          {['Analysing facts', 'Establishing liability', 'Drafting prayer'].map((step, i) => (
            <motion.span
              key={step}
              className="text-[10px] font-bold uppercase tracking-widest text-neutral-600 px-2 py-1 rounded-full border border-white/5"
              animate={{ opacity: [0.4, 1, 0.4] }}
              transition={{ duration: 1.5, delay: i * 0.5, repeat: Infinity }}
            >
              {step}
            </motion.span>
          ))}
        </div>
      </div>
    </div>
  )
}

function ErrorState({ message, onBack }) {
  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] flex items-center justify-center">
      <div className="text-center max-w-md px-4">
        <div className="w-16 h-16 mx-auto mb-5 bg-red-500/10 rounded-full flex items-center justify-center border border-red-500/20">
          <AlertCircle size={30} className="text-red-400" />
        </div>
        <h2 className="text-xl font-bold text-white mb-2">Could Not Generate Draft</h2>
        <p className="text-neutral-400 text-sm mb-6">{message || 'An unexpected error occurred. Please try again.'}</p>
        <button
          onClick={onBack}
          className="text-orange-500 hover:text-orange-400 font-bold text-sm underline underline-offset-4 transition-colors"
        >
          ← Go Back
        </button>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------
export default function DocumentPreview() {
  const { docType } = useParams()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const caseId = searchParams.get('caseId')

  const [draft, setDraft]           = useState(null)
  const [caseData, setCaseData]     = useState(null)
  const [loading, setLoading]       = useState(true)
  const [loadingLabel, setLoadingLabel] = useState('Checking saved draft…')
  const [error, setError]           = useState(null)
  const [downloading, setDownloading] = useState(false)
  const [editOpen, setEditOpen]     = useState(false)
  const [regenerating, setRegenerating] = useState(false)

  // ── Fetch AI Draft (check persisted draft first, generate only on miss) ─────
  const fetchDraft = useCallback(async (forceRegenerate = false) => {
    if (!caseId) {
      setError('No case ID provided. Please navigate here from a saved case.')
      setLoading(false)
      return
    }
    setLoading(true)
    setError(null)

    // Step 1: Try to retrieve the persisted draft (no LLM cost)
    if (!forceRegenerate) {
      try {
        setLoadingLabel('Retrieving saved draft…')
        const res = await fetch(`${API_BASE}/api/document/draft/${caseId}`, {
          headers: getAuthHeader(),
        })
        if (res.ok) {
          setDraft(await res.json())
          setLoading(false)
          return  // ✔ Persisted draft found — done, no LLM call needed
        }
        // 404 = no persisted draft yet, fall through to generate
        if (res.status !== 404) {
          const err = await res.json().catch(() => ({}))
          throw new Error(err.detail || 'Failed to load saved draft.')
        }
      } catch (e) {
        if (e.message && !e.message.includes('404')) {
          setError(e.message)
          setLoading(false)
          return
        }
        // Network error or 404 — proceed to generate
      }
    }

    // Step 2: Generate (and persist) via the AI pipeline
    try {
      setLoadingLabel(forceRegenerate ? 'Regenerating draft via AI…' : 'Drafting your legal complaint…')
      const res = await fetch(`${API_BASE}/api/document/ai-draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
        body: JSON.stringify({ case_id: caseId, force_regenerate: forceRegenerate }),
      })
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Failed to generate AI draft.')
      }
      setDraft(await res.json())
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
      setRegenerating(false)
    }
  }, [caseId])

  // ── Load case data for pre-filling the Edit modal ─────────────────────────
  const fetchCase = useCallback(async () => {
    if (!caseId) return
    try {
      const c = await getCaseById(caseId)
      setCaseData(c)
    } catch (_) { /* non-critical — modal still opens */ }
  }, [caseId])

  useEffect(() => {
    fetchDraft()
    fetchCase()
  }, [fetchDraft, fetchCase])

  // ── Download PDF ──────────────────────────────────────────────────────────
  const handleDownload = async () => {
    setDownloading(true)
    try {
      const url = new URL(`${API_BASE}/api/document/download/${caseId}`)
      url.searchParams.append('doc_type', docType || 'complaint')
      const sessionId = localStorage.getItem('nyaaypath_session_id')
      if (sessionId) url.searchParams.append('session_id', sessionId)
      const res = await fetch(url.toString(), { headers: getAuthHeader() })
      if (!res.ok) throw new Error('Download failed. Please try again.')
      const blob = await res.blob()
      const objectUrl = window.URL.createObjectURL(blob)
      const a = window.document.createElement('a')
      a.href = objectUrl
      a.download = `${docType || 'complaint'}_case_${caseId}.pdf`
      window.document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(objectUrl)
    } catch (e) {
      alert(e.message || 'Download failed. Please try again.')
    } finally {
      setDownloading(false)
    }
  }

  // ── After edit save: force-regenerate draft (case data changed) ───────────
  const handleEditSave = useCallback((updatedCase) => {
    setCaseData(updatedCase)
    setEditOpen(false)
    setDraft(null)
    fetchDraft(true)   // force_regenerate=true: case facts changed, new draft required
  }, [fetchDraft])

  // ── Explicit Regenerate action (overwrites versioned draft, requires confirm) ─
  const handleRegenerate = useCallback(async () => {
    if (!window.confirm(
      'This will overwrite the current draft with a newly generated version.\n\n' +
      'The existing draft will be permanently replaced.\n\nContinue?'
    )) return
    setRegenerating(true)
    setDraft(null)
    fetchDraft(true)
  }, [fetchDraft])


  // ── States ────────────────────────────────────────────────────────────────
  if (loading) return <LoadingState label={loadingLabel} />
  if (error || !draft) return <ErrorState message={error} onBack={() => navigate(-1)} />

  const hasAnnexures = draft.annexures && draft.annexures.length > 0
  const prayerItems  = draft.prayer || draft.relief || []
  const hasPrayer    = prayerItems.length > 0

  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] text-neutral-200 font-sans">
      {/* Ambient glow */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[280px] bg-orange-500/[0.035] blur-[130px] rounded-full pointer-events-none" />

      <div className="relative z-10 max-w-4xl mx-auto px-4 sm:px-6 py-10">

        {/* ── Header ── */}
        <div className="flex items-start justify-between mb-8 flex-wrap gap-4">
          <div>
            <button
              onClick={() => navigate(-1)}
              className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-neutral-500 hover:text-neutral-300 transition-colors mb-4"
            >
              <ArrowLeft size={13} /> Back
            </button>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">AI Complaint Draft</h1>
            <p className="text-neutral-500 text-sm mt-1.5">
              Consumer Protection Act, 2019 — Court-ready format
            </p>
            {draft.model_used && (
              <p className="text-neutral-600 text-xs mt-1 flex items-center gap-1.5">
                <Scale size={11} /> Generated by {draft.model_used}
              </p>
            )}
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            {/* Regenerate Draft button — intentional overwrite, requires confirm */}
            <button
              id="regenerate-draft-btn"
              onClick={handleRegenerate}
              disabled={regenerating}
              title="Overwrite existing draft with a new AI-generated version"
              className="flex items-center gap-2 bg-white/[0.04] border border-white/10 px-4 py-2.5 rounded-full text-xs font-semibold text-neutral-500 hover:bg-red-500/10 hover:border-red-500/30 hover:text-red-400 transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {regenerating
                ? <><Loader2 size={12} className="animate-spin" /> Regenerating…</>
                : <><Edit3 size={12} /> Regenerate</>}
            </button>

            {/* Edit Details button */}
            <button
              id="edit-case-btn"
              onClick={() => setEditOpen(true)}
              className="flex items-center gap-2 bg-white/[0.04] border border-white/10 px-5 py-2.5 rounded-full text-sm font-semibold text-neutral-300 hover:bg-orange-500/10 hover:border-orange-500/30 hover:text-orange-400 transition-all"
            >
              <Edit3 size={14} /> Edit Details
            </button>

            <button
              onClick={handleDownload}
              disabled={downloading}
              className="flex items-center gap-2 bg-orange-500 text-white px-5 py-2.5 rounded-full text-sm font-bold hover:bg-orange-400 transition-all shadow-[0_0_18px_rgba(249,115,22,0.25)] disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {downloading
                ? <><Loader2 size={14} className="animate-spin" /> Downloading…</>
                : <><Download size={14} /> Download PDF</>
              }
            </button>
          </div>
        </div>

        {/* ── Status badge ── */}
        <div className="flex items-center gap-2 mb-8 bg-green-500/[0.07] border border-green-500/20 rounded-xl px-4 py-3 text-green-400 text-sm font-medium w-fit">
          <CheckCircle2 size={14} />
          AI draft generated — review all sections carefully before filing
        </div>

        {/* ── Document card ── */}
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4, ease: 'easeOut' }}
          className="bg-white/[0.015] border border-white/[0.07] rounded-[2rem] overflow-hidden shadow-[0_0_60px_rgba(0,0,0,0.6)]"
        >
          {/* Title bar */}
          <div className="bg-white/[0.02] border-b border-white/[0.07] px-8 py-6">
            <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1.5">Document Title</p>
            <h2 className="text-lg font-bold text-white leading-snug">{draft.title}</h2>
            <p className="text-neutral-500 text-xs mt-2 flex items-center gap-1.5">
              <MapPin size={10} /> {draft.jurisdiction}
            </p>
          </div>

          <div className="p-5 md:p-7 space-y-1">

            <Section icon={UserCheck} title="Parties to the Complaint" accent="teal">
              <PartiesCard
                complainant={draft.parties?.complainant || '—'}
                oppositeParty={draft.parties?.opposite_party || '—'}
              />
            </Section>

            <Section icon={BookOpen} title="Facts of the Case" accent="orange">
              <p className="whitespace-pre-wrap leading-7 text-neutral-300">
                {draft.facts_of_case || draft.facts}
              </p>
            </Section>

            {draft.details_of_dispute && (
              <Section icon={ShieldAlert} title="Details of Dispute" accent="rose">
                <p className="whitespace-pre-wrap leading-7 text-neutral-300">{draft.details_of_dispute}</p>
              </Section>
            )}

            {draft.pre_litigation_efforts && (
              <Section icon={MessageSquare} title="Pre-Litigation Efforts" accent="blue" defaultOpen={false}>
                <p className="whitespace-pre-wrap leading-7 text-neutral-300">{draft.pre_litigation_efforts}</p>
              </Section>
            )}

            {draft.cause_of_action && (
              <Section icon={Gavel} title="Cause of Action" accent="purple" defaultOpen={false}>
                <p className="whitespace-pre-wrap leading-7 text-neutral-300">{draft.cause_of_action}</p>
              </Section>
            )}

            {draft.jurisdiction_note && (
              <Section icon={MapPin} title="Jurisdiction" accent="indigo" defaultOpen={false}>
                <p className="whitespace-pre-wrap leading-7 text-neutral-300">{draft.jurisdiction_note}</p>
              </Section>
            )}

            {hasAnnexures && (
              <Section
                icon={Paperclip}
                title="Annexures"
                badge={`${draft.annexures.length} document${draft.annexures.length !== 1 ? 's' : ''}`}
                accent="amber"
                defaultOpen={false}
              >
                <AnnexureList items={draft.annexures} />
              </Section>
            )}

            {hasPrayer && (
              <Section icon={List} title="Prayer — Relief Sought" accent="green">
                <div className="mb-3 text-[11px] font-semibold text-neutral-500 uppercase tracking-wider">
                  It is therefore most respectfully prayed that this Hon'ble Commission may be pleased to:
                </div>
                <PrayerList items={prayerItems} />
              </Section>
            )}

            {!draft.details_of_dispute && draft.grounds && (
              <Section icon={ClipboardList} title="Grounds for Relief" accent="rose">
                {Array.isArray(draft.grounds) ? (
                  <ul className="list-disc list-inside space-y-2">
                    {draft.grounds.map((g, i) => <li key={i}>{g}</li>)}
                  </ul>
                ) : (
                  <p className="whitespace-pre-wrap leading-7">{draft.grounds}</p>
                )}
              </Section>
            )}

            {draft.verification && (
              <Section icon={FileText} title="Verification" accent="green" defaultOpen={false}>
                <VerificationBox text={draft.verification} />
              </Section>
            )}

          </div>
        </motion.div>

        {/* ── Disclaimer ── */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.5, duration: 0.4 }}
          className="mt-5 flex items-start gap-3 bg-amber-500/[0.06] border border-amber-500/20 rounded-2xl px-5 py-4 text-amber-400 text-sm"
        >
          <ShieldAlert size={15} className="flex-shrink-0 mt-0.5" />
          <p>
            <strong>Review carefully before filing.</strong>{' '}
            This draft was generated by AI based on your inputs. Verify all facts, dates, amounts,
            and party details. Physically sign the complaint before submitting it to the
            Consumer Disputes Redressal Commission. This is legal information, not legal advice.
          </p>
        </motion.div>

      </div>

      {/* ── Edit Case Modal ── */}
      {editOpen && (
        <EditCaseModal
          caseData={caseData || { id: caseId }}
          onSave={handleEditSave}
          onClose={() => setEditOpen(false)}
        />
      )}
    </div>
  )
}
