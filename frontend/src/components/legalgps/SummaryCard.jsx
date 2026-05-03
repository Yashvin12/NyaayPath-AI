/**
 * SummaryCard — displays the AI assessment headline, subtext, and notes.
 * Color-codes the card border based on the recommended action.
 */
import { ShieldCheck, AlertTriangle, XCircle, FileText } from 'lucide-react'

const ASSESSMENT_CONFIG = {
  proceed: {
    border: 'border-emerald-500/40',
    glow: 'shadow-[0_0_30px_-5px_rgba(16,185,129,0.2)]',
    badge: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
    icon: ShieldCheck,
    label: 'Ready to Proceed',
    iconColor: 'text-emerald-400',
  },
  urgent_action: {
    border: 'border-amber-500/40',
    glow: 'shadow-[0_0_30px_-5px_rgba(245,158,11,0.2)]',
    badge: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
    icon: AlertTriangle,
    label: 'Urgent Action Needed',
    iconColor: 'text-amber-400',
  },
  consult_lawyer: {
    border: 'border-red-500/40',
    glow: 'shadow-[0_0_30px_-5px_rgba(239,68,68,0.2)]',
    badge: 'bg-red-500/10 text-red-400 border-red-500/30',
    icon: XCircle,
    label: 'Consult a Lawyer',
    iconColor: 'text-red-400',
  },
}

export default function SummaryCard({ summary, caseAssessment, notes }) {
  const action = caseAssessment?.recommended_action || 'proceed'
  const config = ASSESSMENT_CONFIG[action] || ASSESSMENT_CONFIG.proceed
  const Icon = config.icon

  return (
    <div className={`bg-white/[0.02] backdrop-blur-xl border rounded-2xl p-6 sm:p-8 ${config.border} ${config.glow}`}>
      {/* Badge */}
      <div className="flex items-center gap-3 mb-5">
        <span className={`inline-flex items-center gap-2 text-xs font-bold uppercase tracking-widest px-3.5 py-1.5 rounded-full border ${config.badge}`}>
          <Icon size={13} />
          {config.label}
        </span>
      </div>

      {/* Headline + Subtext */}
      <h2 className="text-xl sm:text-2xl font-extrabold text-white tracking-tight mb-2">
        {summary?.headline || 'Analyzing your case...'}
      </h2>
      <p className="text-neutral-400 text-sm leading-relaxed mb-6">
        {summary?.subtext}
      </p>

      {/* Notes */}
      {notes?.length > 0 && (
        <div className="border-t border-white/5 pt-5">
          <h3 className="text-[10px] font-bold uppercase tracking-widest text-neutral-500 mb-3 flex items-center gap-2">
            <FileText size={12} /> Case Notes
          </h3>
          <ul className="space-y-2">
            {notes.map((note, i) => (
              <li key={i} className="flex items-start gap-2.5 text-sm text-neutral-400">
                <span className={`mt-[5px] w-1.5 h-1.5 rounded-full flex-shrink-0 ${config.iconColor.replace('text-', 'bg-')}`} />
                {note}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
