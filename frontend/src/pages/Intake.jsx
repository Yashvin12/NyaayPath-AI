import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  FileText,
} from 'lucide-react'
import { MOCK_INTAKE_QUESTIONS, submitIntake } from '../services/api.js'

export default function Intake() {
  const navigate = useNavigate()
  const [currentStep, setCurrentStep] = useState(0)
  const [answers, setAnswers] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [result, setResult] = useState(null)

  const questions = MOCK_INTAKE_QUESTIONS
  const question = questions[currentStep]
  const progress = ((currentStep + 1) / questions.length) * 100
  const isLast = currentStep === questions.length - 1
  const currentAnswer = answers[question?.id] || ''

  const canProceed = () => {
    if (!question.required) return true
    if (question.type === 'checklist') return Array.isArray(currentAnswer) && currentAnswer.length > 0
    return String(currentAnswer).trim() !== ''
  }

  const handleAnswer = (value) => {
    setAnswers((prev) => ({ ...prev, [question.id]: value }))
  }

  const handleChecklistToggle = (option) => {
    const current = Array.isArray(currentAnswer) ? currentAnswer : []
    const updated = current.includes(option)
      ? current.filter((o) => o !== option)
      : [...current, option]
    handleAnswer(updated)
  }

  const handleNext = async () => {
    if (!canProceed()) return

    if (isLast) {
      setSubmitting(true)
      try {
        const res = await submitIntake(answers)
        setResult(res)
      } catch {
        // Handle error
      } finally {
        setSubmitting(false)
      }
      return
    }

    setCurrentStep((prev) => prev + 1)
  }

  const handleBack = () => {
    if (currentStep > 0) setCurrentStep((prev) => prev - 1)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey && question.type !== 'free_text') {
      e.preventDefault()
      handleNext()
    }
  }

  const renderContent = () => {
    // === Result Screen ===
    if (result) {
      return (
        <motion.div
          className="text-center"
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4 }}
        >
          <div className="w-20 h-20 bg-green-500/10 text-green-500 rounded-full flex items-center justify-center mx-auto mb-6 border border-green-500/20 shadow-[0_0_30px_rgba(34,197,94,0.2)]">
            <CheckCircle2 size={40} aria-hidden="true" />
          </div>
          <h2 className="text-3xl font-extrabold text-white mb-2">Case Analysis Complete</h2>
          <p className="text-neutral-400 mb-8">
            Here's what NyaayPath found for your case:
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-10 text-left">
            <div className="bg-white/[0.02] border border-white/5 rounded-xl p-5 hover:bg-white/[0.04] transition-colors">
              <span className="block text-xs font-bold text-neutral-500 uppercase tracking-widest mb-1">Issue Type</span>
              <span className="text-sm font-semibold text-neutral-200 capitalize">
                {result.analysis.issueType.replace('_', ' ')}
              </span>
            </div>
            <div className="bg-white/[0.02] border border-white/5 rounded-xl p-5 hover:bg-white/[0.04] transition-colors">
              <span className="block text-xs font-bold text-neutral-500 uppercase tracking-widest mb-1">Applicable Law</span>
              <span className="text-sm font-semibold text-neutral-200">{result.analysis.applicableLaw}</span>
            </div>
            <div className="bg-white/[0.02] border border-white/5 rounded-xl p-5 hover:bg-white/[0.04] transition-colors">
              <span className="block text-xs font-bold text-neutral-500 uppercase tracking-widest mb-1">Jurisdiction</span>
              <span className="text-sm font-semibold text-neutral-200">{result.analysis.jurisdiction}</span>
            </div>
            <div className="bg-white/[0.02] border border-white/5 rounded-xl p-5 hover:bg-white/[0.04] transition-colors">
              <span className="block text-xs font-bold text-neutral-500 uppercase tracking-widest mb-1">Court Fee</span>
              <span className="text-sm font-semibold text-neutral-200">{result.analysis.courtFee}</span>
            </div>
            <div className="bg-white/[0.02] border border-white/5 rounded-xl p-5 hover:bg-white/[0.04] transition-colors">
              <span className="block text-xs font-bold text-neutral-500 uppercase tracking-widest mb-1">Limitation Period</span>
              <span className="text-sm font-semibold text-green-400 flex items-center gap-1.5">
                <CheckCircle2 size={14} /> {result.analysis.daysRemaining} days remaining
              </span>
            </div>
            <div className="bg-white/[0.02] border border-white/5 rounded-xl p-5 hover:bg-white/[0.04] transition-colors">
              <span className="block text-xs font-bold text-neutral-500 uppercase tracking-widest mb-1">Confidence</span>
              <span className="text-sm font-semibold text-orange-400">
                {Math.round(result.analysis.confidenceScore * 100)}%
              </span>
            </div>
          </div>

          <div className="flex justify-center gap-4 flex-wrap">
            <button
              onClick={() => navigate('/document/complaint')}
              className="flex items-center gap-2 bg-orange-500 text-white px-8 py-3.5 rounded-full font-bold hover:bg-orange-400 hover:scale-105 hover:shadow-[0_0_20px_rgba(249,115,22,0.4)] transition-all"
            >
              <FileText size={18} />
              Generate Complaint
            </button>
            <button
              onClick={() => navigate('/legal-gps')}
              className="flex items-center gap-2 bg-white/5 border border-white/10 text-white px-8 py-3.5 rounded-full font-bold hover:bg-white/10 hover:-translate-y-0.5 transition-all"
            >
              View Legal GPS
              <ArrowRight size={18} />
            </button>
          </div>
        </motion.div>
      )
    }

    // === Question Flow ===
    return (
      <>
        {/* Progress Bar */}
        <div className="w-full h-1.5 bg-white/5 rounded-full overflow-hidden mb-3" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
          <div className="h-full bg-gradient-to-r from-orange-600 to-orange-400 rounded-full transition-all duration-500 ease-out" style={{ width: `${progress}%` }} />
        </div>
        <div className="text-xs font-bold text-neutral-500 uppercase tracking-widest mb-10">
          Step {currentStep + 1} of {questions.length}
        </div>

        {/* Question Area */}
        <div className="flex-1">
          <AnimatePresence mode="wait">
            <motion.div
              key={question.id}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
            >
              <h2 className="text-2xl md:text-3xl font-bold text-white mb-8 leading-snug">{question.question}</h2>

              {/* --- Input Types --- */}
              {question.type === 'free_text' && (
                <textarea
                  className="w-full bg-white/[0.02] shadow-inner backdrop-blur-md border border-white/5 rounded-2xl p-5 text-white text-lg focus:border-orange-500/50 focus:bg-white/[0.05] focus:shadow-[0_0_25px_rgba(249,115,22,0.1)] outline-none transition-all placeholder-neutral-500 resize-y min-h-[160px] scrollbar-hide"
                  value={currentAnswer}
                  onChange={(e) => handleAnswer(e.target.value)}
                  placeholder={question.placeholder}
                  autoFocus
                  aria-label={question.question}
                />
              )}

              {question.type === 'text' && (
                <input
                  type="text"
                  className="w-full bg-white/[0.02] shadow-inner backdrop-blur-md border border-white/5 rounded-2xl p-5 text-white text-lg focus:border-orange-500/50 focus:bg-white/[0.05] focus:shadow-[0_0_25px_rgba(249,115,22,0.1)] outline-none transition-all placeholder-neutral-500"
                  value={currentAnswer}
                  onChange={(e) => handleAnswer(e.target.value)}
                  placeholder={question.placeholder}
                  autoFocus
                  aria-label={question.question}
                  autoComplete="off"
                />
              )}

              {question.type === 'number' && (
                <div className="flex items-center">
                  {question.prefix && (
                    <span className="flex items-center justify-center h-[68px] px-6 bg-white/[0.02] shadow-inner border border-white/5 border-r-0 rounded-l-2xl text-lg font-bold text-neutral-400">
                      {question.prefix}
                    </span>
                  )}
                  <input
                    type="number"
                    className={`flex-1 bg-white/[0.02] shadow-inner backdrop-blur-md border border-white/5 ${question.prefix ? 'rounded-r-2xl' : 'rounded-2xl'} p-5 h-[68px] text-white text-lg focus:border-orange-500/50 focus:bg-white/[0.05] focus:shadow-[0_0_25px_rgba(249,115,22,0.1)] outline-none transition-all placeholder-neutral-500`}
                    value={currentAnswer}
                    onChange={(e) => handleAnswer(e.target.value)}
                    placeholder={question.placeholder}
                    autoFocus
                    aria-label={question.question}
                    inputMode="numeric"
                    autoComplete="off"
                  />
                </div>
              )}

              {question.type === 'date' && (
                <input
                  type="date"
                  className="w-full bg-white/[0.02] shadow-inner backdrop-blur-md border border-white/5 rounded-2xl p-5 text-white text-lg focus:border-orange-500/50 focus:bg-white/[0.05] focus:shadow-[0_0_25px_rgba(249,115,22,0.1)] outline-none transition-all [color-scheme:dark]"
                  value={currentAnswer}
                  onChange={(e) => handleAnswer(e.target.value)}
                  autoFocus
                  aria-label={question.question}
                />
              )}

              {question.type === 'choice' && (
                <div className="flex flex-col gap-3" role="radiogroup" aria-label={question.question}>
                  {question.options.map((opt) => {
                    const isSelected = currentAnswer === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        className={`flex items-center gap-4 w-full p-5 rounded-2xl text-left cursor-pointer transition-all duration-300 ${
                          isSelected 
                            ? 'border-2 border-orange-500/60 bg-orange-500/10 text-white font-semibold shadow-[0_0_20px_rgba(249,115,22,0.15)] scale-[1.02]' 
                            : 'border border-white/10 bg-white/[0.04] text-neutral-200 hover:bg-white/[0.06] hover:border-white/20'
                        }`}
                        onClick={() => handleAnswer(opt)}
                        role="radio"
                        aria-checked={isSelected}
                      >
                        <div className={`w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0 transition-colors ${isSelected ? 'border-orange-500' : 'border-neutral-500'}`}>
                          {isSelected && <div className="w-2.5 h-2.5 bg-orange-500 rounded-full" />}
                        </div>
                        {opt}
                      </button>
                    )
                  })}
                </div>
              )}

              {question.type === 'checklist' && (
                <div className="flex flex-col gap-3" role="group" aria-label={question.question}>
                  {question.options.map((opt) => {
                    const isSelected = Array.isArray(currentAnswer) && currentAnswer.includes(opt)
                    return (
                      <button
                        key={opt}
                        type="button"
                        className={`flex items-center gap-4 w-full p-5 rounded-2xl text-left cursor-pointer transition-all duration-300 ${
                          isSelected 
                            ? 'border-2 border-orange-500/60 bg-orange-500/10 text-white font-semibold shadow-[0_0_20px_rgba(249,115,22,0.15)] scale-[1.02]' 
                            : 'border border-white/10 bg-white/[0.04] text-neutral-200 hover:bg-white/[0.06] hover:border-white/20'
                        }`}
                        onClick={() => handleChecklistToggle(opt)}
                        role="checkbox"
                        aria-checked={isSelected}
                      >
                        <div className={`w-5 h-5 rounded-md border-2 flex items-center justify-center flex-shrink-0 transition-colors ${isSelected ? 'border-orange-500 bg-orange-500' : 'border-neutral-500'}`}>
                          {isSelected && <CheckCircle2 size={12} className="text-white" strokeWidth={4} />}
                        </div>
                        {opt}
                      </button>
                    )
                  })}
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>

        {/* Navigation */}
        <div className="flex justify-between items-center pt-8 mt-16 border-t border-white/10">
          <button
            className={`flex items-center gap-2 font-semibold transition-all ${currentStep === 0 ? 'text-white/20 cursor-not-allowed' : 'text-neutral-400 hover:text-white'}`}
            onClick={handleBack}
            disabled={currentStep === 0}
          >
            <ArrowLeft size={18} />
            Back
          </button>
          
          <button
            className={`flex items-center gap-2 px-8 py-3.5 rounded-full font-bold transition-all ${
              !canProceed() 
                ? 'bg-white/5 text-white/30 cursor-not-allowed' 
                : 'bg-orange-500 text-white hover:bg-orange-400 hover:scale-105 shadow-[0_0_15px_rgba(249,115,22,0.4)]'
            }`}
            onClick={handleNext}
            disabled={!canProceed() || submitting}
          >
            {isLast ? (
              <>
                {submitting ? 'Analyzing...' : 'Analyze My Case'}
                <CheckCircle2 size={18} />
              </>
            ) : (
              <>
                Continue
                <ArrowRight size={18} />
              </>
            )}
          </button>
        </div>
      </>
    )
  }

  return (
    <div className="relative min-h-[calc(100vh-64px)] w-full overflow-hidden flex flex-col font-sans bg-[#050505] text-neutral-200">
      
      {/* Cinematic Background Video */}
      <motion.div 
        className="absolute inset-0 overflow-hidden z-0 pointer-events-none"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 1.5 }}
      >
        <video
          className="absolute inset-0 w-full h-full object-cover"
          src="/startcase_video_v2.mp4"
          autoPlay
          muted
          loop
          playsInline
          aria-hidden="true"
        />
        {/* Layer 1: The Blur */}
        <div className="absolute inset-0 backdrop-blur-[6px]" />
        
        {/* Layer 2: The Dark Fade */}
        <div className="absolute inset-0 bg-gradient-to-t from-[#050505] via-[#050505]/70 to-[#050505]/40" />
      </motion.div>

      {/* Main Glassmorphic Panel Container */}
      <div className="flex-1 container relative z-10 py-12 lg:py-24" onKeyDown={!result ? handleKeyDown : undefined}>
        <div className="max-w-2xl mx-auto bg-white/[0.02] backdrop-blur-2xl border border-white/5 rounded-[2rem] p-6 md:p-12 shadow-[0_0_50px_rgba(0,0,0,0.5)] shadow-[inset_0_1px_1px_rgba(255,255,255,0.05)] relative overflow-hidden">
          {renderContent()}
        </div>
      </div>
    </div>
  )
}
