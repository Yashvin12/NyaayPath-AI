/**
 * ProgressBar — animated horizontal progress bar with step count and progress_message.
 */
import { motion } from 'framer-motion'

export default function ProgressBar({ progress, progressMessage }) {
  const { total_steps = 0, completed_steps = 0, percentage = 0 } = progress || {}

  return (
    <div className="bg-white/[0.02] backdrop-blur-xl border border-white/10 rounded-2xl p-6 sm:p-7">
      {/* Header row */}
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm font-semibold text-neutral-300">Overall Progress</span>
        <span className="text-sm font-bold text-white tabular-nums">
          {completed_steps} / {total_steps} steps
        </span>
      </div>

      {/* Bar track */}
      <div className="w-full h-2.5 bg-white/5 rounded-full overflow-hidden mb-4">
        <motion.div
          className="h-full bg-gradient-to-r from-orange-500 to-amber-400 rounded-full shadow-[0_0_12px_rgba(249,115,22,0.5)]"
          initial={{ width: 0 }}
          animate={{ width: `${percentage}%` }}
          transition={{ duration: 1.2, ease: 'easeOut' }}
        />
      </div>

      {/* Progress message */}
      {progressMessage && (
        <p className="text-xs text-neutral-500 leading-relaxed">{progressMessage}</p>
      )}
    </div>
  )
}
