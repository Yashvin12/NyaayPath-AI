/**
 * StepCard — a single expandable procedure step card with:
 *   - Completion toggle (calls POST /api/procedure/{caseId}/step)
 *   - Optimistic UI update
 *   - why, tip, action buttons
 */
import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  CheckCircle2,
  Circle,
  ChevronDown,
  ExternalLink,
  FileText,
  Lightbulb,
  Info,
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function StepCard({ step, caseId, onStatusChange }) {
  const [expanded, setExpanded] = useState(false)
  const [updating, setUpdating] = useState(false)
  const navigate = useNavigate()

  const isCompleted = step.status === 'completed'

  const handleToggle = async (e) => {
    e.stopPropagation()
    const newStatus = isCompleted ? 'pending' : 'completed'

    // Optimistic UI — update immediately, refetch in background
    onStatusChange(step.step_number, newStatus)

    setUpdating(true)
    try {
      const res = await fetch(`${API_BASE}/api/procedure/${caseId}/step`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ step_number: step.step_number, status: newStatus }),
      })
      if (!res.ok) {
        // Revert on failure
        onStatusChange(step.step_number, isCompleted ? 'completed' : 'pending')
      }
    } catch {
      onStatusChange(step.step_number, isCompleted ? 'completed' : 'pending')
    } finally {
      setUpdating(false)
    }
  }

  return (
    <motion.div
      layout
      className={`border rounded-2xl overflow-hidden transition-colors duration-300 ${
        isCompleted
          ? 'bg-emerald-500/[0.03] border-emerald-500/20'
          : 'bg-white/[0.02] border-white/10'
      }`}
    >
      {/* ── Card Header (always visible) ── */}
      <div
        className="flex items-center gap-4 p-5 sm:p-6 cursor-pointer select-none"
        onClick={() => setExpanded((p) => !p)}
      >
        {/* Completion Toggle */}
        <button
          onClick={handleToggle}
          disabled={updating}
          aria-label={isCompleted ? 'Mark as pending' : 'Mark as completed'}
          className={`flex-shrink-0 transition-all duration-200 ${
            updating ? 'opacity-50 cursor-wait' : 'hover:scale-110'
          }`}
        >
          {isCompleted ? (
            <CheckCircle2 size={26} className="text-emerald-400 drop-shadow-[0_0_8px_rgba(52,211,153,0.4)]" />
          ) : (
            <Circle size={26} className="text-neutral-600 hover:text-neutral-400" />
          )}
        </button>

        {/* Step number + Title */}
        <div className="flex-1 min-w-0">
          <span className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 block mb-0.5">
            Step {step.step_number}
          </span>
          <h3
            className={`text-base sm:text-lg font-bold tracking-tight truncate transition-colors ${
              isCompleted ? 'text-emerald-300 line-through decoration-emerald-500/30' : 'text-white'
            }`}
          >
            {step.title}
          </h3>
        </div>

        {/* Status badge */}
        <span
          className={`hidden sm:inline-flex text-[10px] font-bold uppercase tracking-widest px-3 py-1 rounded-full border flex-shrink-0 ${
            isCompleted
              ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'
              : 'bg-white/5 text-neutral-500 border-white/10'
          }`}
        >
          {isCompleted ? 'Completed' : 'Pending'}
        </span>

        {/* Expand chevron */}
        <motion.div
          animate={{ rotate: expanded ? 180 : 0 }}
          transition={{ duration: 0.2 }}
          className="flex-shrink-0"
        >
          <ChevronDown size={18} className="text-neutral-500" />
        </motion.div>
      </div>

      {/* ── Expandable Body ── */}
      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            key="body"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
            className="overflow-hidden"
          >
            <div className="px-5 sm:px-6 pb-6 border-t border-white/5 pt-5 space-y-5">
              {/* Description */}
              <p className="text-sm text-neutral-300 leading-relaxed">{step.description}</p>

              {/* Why + Tip */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="bg-white/[0.02] border border-white/5 rounded-xl p-4">
                  <h4 className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-2">
                    <Info size={12} /> Why this matters
                  </h4>
                  <p className="text-xs text-neutral-400 leading-relaxed">{step.why}</p>
                </div>
                <div className="bg-orange-500/[0.03] border border-orange-500/10 rounded-xl p-4">
                  <h4 className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-widest text-orange-500/70 mb-2">
                    <Lightbulb size={12} /> Pro Tip
                  </h4>
                  <p className="text-xs text-neutral-400 leading-relaxed">{step.tip}</p>
                </div>
              </div>

              {/* Action buttons */}
              {(step.can_generate_document || step.external_link) && (
                <div className="flex flex-wrap gap-3 pt-1">
                  {step.can_generate_document && (
                    <button 
                      onClick={(e) => {
                        e.stopPropagation();
                        const docType = step.title.toLowerCase().includes('notice') ? 'legal_notice' : 'complaint';
                        navigate(`/document/${docType}?caseId=${caseId}`);
                      }}
                      className="inline-flex items-center gap-2 bg-orange-500 hover:bg-orange-400 text-white text-sm font-bold px-5 py-2.5 rounded-full shadow-[0_0_15px_rgba(249,115,22,0.3)] hover:scale-105 transition-all"
                    >
                      <FileText size={15} />
                      Generate Document
                    </button>
                  )}
                  {step.external_link && (
                    <a
                      href={step.external_link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 bg-white/5 hover:bg-white/10 text-neutral-300 hover:text-white text-sm font-bold px-5 py-2.5 rounded-full border border-white/10 hover:border-white/20 transition-all"
                    >
                      <ExternalLink size={15} />
                      Open Link
                    </a>
                  )}
                </div>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}
