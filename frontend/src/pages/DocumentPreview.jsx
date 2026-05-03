import { useState, useEffect } from 'react'
import { useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowLeft, Download, Printer, CheckCircle2,
  FileText, Scale, AlertCircle, Loader2, ChevronDown, ChevronUp
} from 'lucide-react'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const getAuthHeader = () => {
  const token = localStorage.getItem('nyaaypath_token')
  return token ? { 'Authorization': `Bearer ${token}` } : {}
}

// ── Section accordion ──
function Section({ title, children, defaultOpen = true }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className="border border-white/10 rounded-2xl overflow-hidden mb-4">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex justify-between items-center px-6 py-4 bg-white/[0.03] hover:bg-white/[0.05] transition-colors text-left"
      >
        <span className="text-xs font-bold uppercase tracking-widest text-orange-400">{title}</span>
        {open ? <ChevronUp size={16} className="text-neutral-500" /> : <ChevronDown size={16} className="text-neutral-500" />}
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden"
          >
            <div className="px-6 py-5 text-neutral-300 text-sm leading-relaxed">
              {children}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export default function DocumentPreview() {
  const { docType } = useParams()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const caseId = searchParams.get('caseId')

  const [draft, setDraft] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [downloading, setDownloading] = useState(false)

  // ── Fetch AI Draft ──
  useEffect(() => {
    if (!caseId) {
      setError('No case ID provided. Please navigate here from a saved case.')
      setLoading(false)
      return
    }

    fetch(`${API_BASE}/api/document/ai-draft`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify({ case_id: caseId }),
    })
      .then(async (res) => {
        if (!res.ok) {
          const err = await res.json().catch(() => ({}))
          throw new Error(err.detail || 'Failed to generate AI draft.')
        }
        return res.json()
      })
      .then(setDraft)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [caseId, docType])

  // ── Download PDF ──
  const handleDownload = async () => {
    setDownloading(true)
    try {
      const url = new URL(`${API_BASE}/api/document/download/${caseId}`)
      url.searchParams.append('doc_type', docType || 'complaint')
      const sessionId = localStorage.getItem('nyaaypath_session_id')
      if (sessionId) url.searchParams.append('session_id', sessionId)

      const res = await fetch(url.toString(), { headers: getAuthHeader() })
      if (!res.ok) throw new Error('Download failed')

      const blob = await res.blob()
      const objectUrl = window.URL.createObjectURL(blob)
      const a = window.document.createElement('a')
      a.href = objectUrl
      a.download = `${docType || 'complaint'}_${caseId}.pdf`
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

  // ── Loading ──
  if (loading) {
    return (
      <div className="min-h-[calc(100vh-64px)] bg-[#050505] flex items-center justify-center">
        <div className="text-center">
          <div className="w-16 h-16 mx-auto mb-5 bg-orange-500/10 rounded-full flex items-center justify-center border border-orange-500/20">
            <Loader2 size={32} className="text-orange-400 animate-spin" />
          </div>
          <p className="text-neutral-400 font-medium">AI is drafting your legal complaint…</p>
          <p className="text-neutral-600 text-sm mt-1">This usually takes 5–15 seconds.</p>
        </div>
      </div>
    )
  }

  // ── Error ──
  if (error || !draft) {
    return (
      <div className="min-h-[calc(100vh-64px)] bg-[#050505] flex items-center justify-center">
        <div className="text-center max-w-md px-4">
          <div className="w-16 h-16 mx-auto mb-5 bg-red-500/10 rounded-full flex items-center justify-center border border-red-500/20">
            <AlertCircle size={32} className="text-red-400" />
          </div>
          <h2 className="text-xl font-bold text-white mb-2">Could Not Generate Draft</h2>
          <p className="text-neutral-400 text-sm mb-6">{error || 'An unexpected error occurred.'}</p>
          <button
            onClick={() => navigate(-1)}
            className="text-orange-500 hover:text-orange-400 font-bold text-sm underline underline-offset-4"
          >
            ← Go Back
          </button>
        </div>
      </div>
    )
  }

  // ── Main render ──
  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] text-neutral-200 font-sans">
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[700px] h-[300px] bg-orange-500/[0.04] blur-[120px] rounded-full pointer-events-none" />

      <div className="relative z-10 max-w-4xl mx-auto px-4 sm:px-6 py-10">

        {/* Header */}
        <div className="flex items-start justify-between mb-8 flex-wrap gap-4">
          <div>
            <button
              onClick={() => navigate(-1)}
              className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-neutral-500 hover:text-neutral-300 transition-colors mb-3"
            >
              <ArrowLeft size={13} /> Back
            </button>
            <h1 className="text-3xl font-extrabold text-white tracking-tight">AI Complaint Draft</h1>
            {draft.model_used && (
              <p className="text-neutral-500 text-xs mt-1 flex items-center gap-1.5">
                <Scale size={12} /> Generated by {draft.model_used}
              </p>
            )}
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            <button
              onClick={() => window.print()}
              className="flex items-center gap-2 bg-white/5 border border-white/10 px-5 py-2.5 rounded-full text-sm font-semibold text-neutral-300 hover:bg-white/10 transition-all"
            >
              <Printer size={15} /> Print
            </button>
            <button
              onClick={handleDownload}
              disabled={downloading}
              className="flex items-center gap-2 bg-orange-500 text-white px-5 py-2.5 rounded-full text-sm font-bold hover:bg-orange-400 transition-all shadow-[0_0_15px_rgba(249,115,22,0.3)] disabled:opacity-50"
            >
              {downloading ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />}
              {downloading ? 'Downloading…' : 'Download PDF'}
            </button>
          </div>
        </div>

        {/* Generated badge */}
        <div className="flex items-center gap-2 mb-8 bg-green-500/10 border border-green-500/20 rounded-xl px-4 py-3 text-green-400 text-sm font-medium w-fit">
          <CheckCircle2 size={15} />
          AI draft generated successfully — review before filing
        </div>

        {/* Document card */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="bg-white/[0.02] border border-white/10 rounded-[2rem] overflow-hidden shadow-[0_0_50px_rgba(0,0,0,0.5)]"
        >
          {/* Title bar */}
          <div className="bg-white/[0.03] border-b border-white/10 px-8 py-6">
            <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Document Title</p>
            <h2 className="text-lg font-bold text-white">{draft.title}</h2>
          </div>

          <div className="p-6 md:p-8 space-y-1">

            {/* Jurisdiction */}
            <Section title="Jurisdiction">
              <p>{draft.jurisdiction}</p>
            </Section>

            {/* Parties */}
            <Section title="Parties">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-white/[0.02] border border-white/10 rounded-xl p-4">
                  <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Complainant</p>
                  <p className="text-white font-semibold">{draft.parties.complainant}</p>
                </div>
                <div className="bg-white/[0.02] border border-white/10 rounded-xl p-4">
                  <p className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-1">Opposite Party</p>
                  <p className="text-white font-semibold">{draft.parties.opposite_party}</p>
                </div>
              </div>
            </Section>

            {/* Facts */}
            <Section title="Facts of the Case">
              <p className="whitespace-pre-wrap">{draft.facts}</p>
            </Section>

            {/* Grounds */}
            <Section title="Grounds for Relief">
              {Array.isArray(draft.grounds) ? (
                <ul className="list-disc list-inside space-y-2">
                  {draft.grounds.map((g, i) => (
                    <li key={i} className="text-neutral-300">{g}</li>
                  ))}
                </ul>
              ) : (
                <p className="whitespace-pre-wrap">{draft.grounds}</p>
              )}
            </Section>

            {/* Relief */}
            <Section title="Prayer / Relief Sought">
              <ol className="list-decimal list-inside space-y-2">
                {draft.relief.map((r, i) => (
                  <li key={i} className="text-neutral-300">{r}</li>
                ))}
              </ol>
            </Section>

          </div>
        </motion.div>

        {/* Disclaimer */}
        <div className="mt-6 flex items-start gap-3 bg-amber-500/10 border border-amber-500/20 rounded-xl px-5 py-4 text-amber-400 text-sm">
          <FileText size={16} className="flex-shrink-0 mt-0.5" />
          <p>
            <strong>Review carefully before filing.</strong> This draft was generated by AI based on your inputs.
            Verify all facts, dates, and amounts. You may need to physically sign the document before submitting
            it to the Consumer Disputes Redressal Commission.
          </p>
        </div>

      </div>
    </div>
  )
}
