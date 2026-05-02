import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { CheckCircle2, Clock, ExternalLink, FileText, AlertTriangle, ChevronDown, Lightbulb } from 'lucide-react'
import { getProcedureSteps } from '../services/api.js'

export default function LegalGPS() {
  const [steps, setSteps] = useState([])
  const [loading, setLoading] = useState(true)
  const [expandedStep, setExpandedStep] = useState(null)

  useEffect(() => {
    getProcedureSteps('case_001')
      .then((data) => {
        setSteps(data)
        const currentIdx = data.findIndex((s) => s.status === 'current')
        if (currentIdx >= 0) setExpandedStep(currentIdx)
      })
      .finally(() => setLoading(false))
  }, [])

  const toggleStep = (idx) => {
    setExpandedStep((prev) => (prev === idx ? null : idx))
  }

  const completedCount = steps.filter((s) => s.status === 'completed').length
  const progressPercent = steps.length > 0 ? Math.round((completedCount / steps.length) * 100) : 0
  const activeLineHeight = steps.length > 0 ? `${(completedCount / (steps.length - 1)) * 100}%` : '0%'

  if (loading) {
    return (
      <div className="min-h-[calc(100vh-64px)] bg-[#050505] flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-white/10 border-t-orange-500 rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] text-neutral-200 font-sans py-12 px-4 sm:px-6 lg:px-8 overflow-hidden relative">
      
      {/* Background Ambience */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-full max-w-5xl h-[500px] bg-orange-500/5 blur-[150px] rounded-full pointer-events-none" />

      <div className="max-w-4xl mx-auto relative z-10">
        
        {/* The Master Tracker (Header) */}
        <div className="bg-white/[0.02] backdrop-blur-xl border border-white/10 rounded-2xl p-6 sm:p-8 mb-16 flex flex-col sm:flex-row justify-between items-center gap-6 shadow-[0_15px_40px_-10px_rgba(0,0,0,0.5)]">
          <div>
            <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight mb-2">Legal GPS</h1>
            <p className="text-neutral-400">Your dynamic pathway through the legal process. Follow each step precisely.</p>
          </div>
          
          {/* Circular Progress Ring */}
          <div className="relative flex items-center justify-center w-24 h-24 flex-shrink-0">
            <svg className="w-full h-full transform -rotate-90 drop-shadow-[0_0_10px_rgba(249,115,22,0.3)]" viewBox="0 0 100 100">
              <circle
                cx="50"
                cy="50"
                r="40"
                fill="transparent"
                stroke="rgba(255,255,255,0.05)"
                strokeWidth="8"
              />
              <motion.circle
                cx="50"
                cy="50"
                r="40"
                fill="transparent"
                stroke="#F97316"
                strokeWidth="8"
                strokeLinecap="round"
                initial={{ strokeDasharray: '0 251.2' }}
                animate={{ strokeDasharray: `${(progressPercent / 100) * 251.2} 251.2` }}
                transition={{ duration: 1.5, ease: 'easeOut', delay: 0.2 }}
              />
            </svg>
            <div className="absolute inset-0 flex items-center justify-center flex-col">
              <span className="text-xl font-extrabold text-white">{progressPercent}%</span>
            </div>
          </div>
        </div>

        {/* The Glowing Vertical Timeline Container */}
        <div className="relative pl-2 sm:pl-6">
          
          {/* Timeline Track Lines */}
          <div className="absolute top-4 bottom-4 left-[23px] sm:left-[39px] w-[3px] bg-white/5 rounded-full" />
          <motion.div 
            className="absolute top-4 left-[23px] sm:left-[39px] w-[3px] bg-orange-500 shadow-[0_0_15px_rgba(249,115,22,0.6)] z-0 origin-top rounded-full"
            initial={{ scaleY: 0 }}
            animate={{ scaleY: 1 }}
            style={{ height: activeLineHeight }}
            transition={{ duration: 1.5, ease: 'easeOut', delay: 0.4 }}
          />

          {/* Steps */}
          <div className="flex flex-col gap-10">
            {steps.map((step, i) => {
              const isExpanded = expandedStep === i;
              const isCompleted = step.status === 'completed';
              const isCurrent = step.status === 'current';

              return (
                <div key={step.step} className="relative z-10 flex gap-6 sm:gap-8">
                  
                  {/* Interactive Node */}
                  <div className="flex-shrink-0 mt-1 relative z-10">
                    {isCompleted ? (
                      <div className="w-8 h-8 rounded-full bg-orange-500 flex items-center justify-center shadow-[0_0_15px_rgba(249,115,22,0.4)]">
                        <CheckCircle2 size={16} className="text-white" strokeWidth={3} />
                      </div>
                    ) : isCurrent ? (
                      <div className="w-8 h-8 rounded-full border-[3px] border-orange-500 bg-[#050505] flex items-center justify-center shadow-[0_0_20px_rgba(249,115,22,0.5)] animate-pulse">
                        <div className="w-2.5 h-2.5 bg-orange-500 rounded-full" />
                      </div>
                    ) : (
                      <div className="w-8 h-8 rounded-full bg-[#050505] border-[2px] border-white/20 flex items-center justify-center shadow-inner">
                        <div className="w-1.5 h-1.5 bg-white/20 rounded-full" />
                      </div>
                    )}
                  </div>

                  {/* Content Area */}
                  <div className="flex-1 pb-2">
                    <button 
                      onClick={() => toggleStep(i)}
                      className="w-full text-left group flex items-start justify-between gap-4 outline-none"
                    >
                      <div className="flex-1">
                        <span className={`text-xs font-bold uppercase tracking-widest mb-1.5 block ${isCompleted || isCurrent ? 'text-orange-500' : 'text-neutral-500'}`}>
                          Step {step.step}
                        </span>
                        <h3 className={`text-xl sm:text-2xl font-bold transition-all duration-300 group-hover:translate-x-1 ${isCurrent ? 'text-white' : 'text-neutral-300'}`}>
                          {step.title}
                        </h3>
                        {!isExpanded && (
                          <p className="text-neutral-500 mt-2 text-sm line-clamp-1 pr-4">{step.description}</p>
                        )}
                      </div>
                      <motion.div 
                        animate={{ rotate: isExpanded ? 180 : 0 }}
                        className={`mt-2 flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center border transition-colors ${isExpanded ? 'bg-white/10 border-white/20 text-white' : 'border-transparent text-neutral-500 group-hover:bg-white/5'}`}
                      >
                        <ChevronDown size={18} />
                      </motion.div>
                    </button>

                    {/* Expandable Glassmorphic Card */}
                    <AnimatePresence>
                      {isExpanded && (
                        <motion.div
                          initial={{ opacity: 0, height: 0, scale: 0.98 }}
                          animate={{ opacity: 1, height: 'auto', scale: 1 }}
                          exit={{ opacity: 0, height: 0, scale: 0.98 }}
                          transition={{ type: 'spring', bounce: 0.2, duration: 0.6 }}
                          className="overflow-hidden"
                        >
                          <div className={`bg-white/[0.02] backdrop-blur-2xl border border-white/5 rounded-xl p-6 sm:p-8 mt-5 relative shadow-[0_15px_40px_-10px_rgba(0,0,0,0.4)] ${isCurrent ? 'border-l-2 border-l-orange-500' : ''}`}>
                            <p className="text-neutral-300 mb-8 leading-relaxed text-sm sm:text-base">
                              {step.description}
                            </p>

                            <div className="flex flex-wrap gap-3 mb-8">
                              {step.duration && (
                                <div className="bg-orange-500/10 text-orange-400 text-xs px-4 py-2 rounded-full flex items-center gap-2 border border-orange-500/20 font-bold tracking-wide">
                                  <Clock size={14} /> {step.duration}
                                </div>
                              )}
                              {step.deadline && (
                                <div className="bg-red-500/10 text-red-400 text-xs px-4 py-2 rounded-full flex items-center gap-2 border border-red-500/20 font-bold tracking-wide">
                                  <AlertTriangle size={14} /> {step.deadline}
                                </div>
                              )}
                            </div>

                            {/* Complex Data Sections */}
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                              
                              {step.documentsNeeded?.length > 0 && (
                                <div>
                                  <h4 className="text-white text-xs font-bold uppercase tracking-widest mb-4 flex items-center gap-2">
                                    <FileText size={16} className="text-orange-500" /> Required Documents
                                  </h4>
                                  <ul className="space-y-3">
                                    {step.documentsNeeded.map(doc => (
                                      <li key={doc} className="flex items-start gap-3 text-sm text-neutral-400 font-medium">
                                        <div className="w-1.5 h-1.5 rounded-full bg-neutral-600 mt-1.5 flex-shrink-0" />
                                        <span>{doc}</span>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}

                              {step.tips?.length > 0 && (
                                <div>
                                  <h4 className="text-white text-xs font-bold uppercase tracking-widest mb-4 flex items-center gap-2">
                                    <Lightbulb size={16} className="text-orange-500" /> Strategic Tips
                                  </h4>
                                  <ul className="space-y-3">
                                    {step.tips.map(tip => (
                                      <li key={tip} className="flex items-start gap-3 text-sm text-neutral-400 font-medium">
                                        <div className="w-1.5 h-1.5 rounded-full bg-orange-500/50 mt-1.5 flex-shrink-0" />
                                        <span>{tip}</span>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>

                            {/* Actions / Links */}
                            <div className="mt-8 pt-6 border-t border-white/5 flex flex-wrap gap-4 items-center justify-between">
                              {step.courtFee && (
                                <div className="text-sm">
                                  <span className="text-neutral-500 font-bold uppercase tracking-wider mr-2 text-[10px]">Est. Court Fee:</span>
                                  <span className="text-white font-extrabold">{step.courtFee}</span>
                                </div>
                              )}
                              
                              <div className="flex items-center gap-4 ml-auto">
                                {step.link && (
                                  <a href={step.link} target="_blank" rel="noopener noreferrer" className="text-sm font-bold text-neutral-400 hover:text-white flex items-center gap-1.5 transition-colors">
                                    <ExternalLink size={16} /> Resources
                                  </a>
                                )}
                                {step.canGenerate && (
                                  <button className="bg-orange-500 text-white px-6 py-3 rounded-full text-sm font-bold hover:bg-orange-400 hover:scale-105 shadow-[0_0_15px_rgba(249,115,22,0.4)] transition-all flex items-center gap-2">
                                    <FileText size={16} /> Generate Document
                                  </button>
                                )}
                              </div>
                            </div>
                            
                          </div>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}
