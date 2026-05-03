import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from 'lucide-react'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const getAuthHeader = () => {
  const token = localStorage.getItem('nyaaypath_token')
  return token ? { 'Authorization': `Bearer ${token}` } : {}
}

const INTAKE_QUESTIONS = [
  {
    id: 'problem_description',
    question: 'Tell me what happened in your own words.',
    type: 'free_text',
    placeholder: 'e.g., I bought a phone from Amazon for ₹18,000 and the screen was defective...',
    required: true,
  },
  {
    id: 'company_name',
    question: 'Who is the company or person responsible?',
    type: 'text',
    placeholder: 'e.g., Samsung India, Flipkart Internet Pvt. Ltd.',
    required: true,
  },
  {
    id: 'complainant_name',
    question: 'What is your full name?',
    type: 'text',
    placeholder: 'e.g., Ramesh Kumar',
    required: true,
  },
  {
    id: 'amount',
    question: 'How much money is involved? (₹ amount)',
    type: 'number',
    placeholder: 'e.g., 15000',
    required: true,
    prefix: '₹',
  },
  {
    id: 'date_of_incident',
    question: 'When did this happen?',
    type: 'date',
    required: true,
  },
  {
    id: 'location',
    question: 'Which state or city are you filing from?',
    type: 'text',
    placeholder: 'e.g., Maharashtra, Mumbai',
    required: true,
  },
  {
    id: 'relief_sought',
    question: 'What outcome do you want?',
    type: 'choice',
    options: ['Full Refund', 'Replacement', 'Compensation', 'Other'],
    required: true,
  },
  {
    id: 'evidence',
    question: 'Do you have any of these documents?',
    type: 'checklist',
    options: ['Bill/Invoice', 'Photos', 'Email/Chat screenshots', 'Warranty card', 'None of these'],
    required: true,
  },
]

export default function Intake() {
  const navigate = useNavigate()
  const [currentStep, setCurrentStep] = useState(0)
  const [answers, setAnswers] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  const questions = INTAKE_QUESTIONS
  const question = questions[currentStep]
  const progress = ((currentStep + 1) / questions.length) * 100
  const isLast = currentStep === questions.length - 1
  const currentAnswer = answers[question?.id] ?? ''

  const canProceed = () => {
    if (!question.required) return true
    if (question.type === 'checklist') return Array.isArray(currentAnswer) && currentAnswer.length > 0
    return String(currentAnswer).trim() !== ''
  }

  const handleAnswer = (value) => {
    setAnswers((prev) => ({ ...prev, [question.id]: value }))
    setError(null)
  }

  const handleChecklistToggle = (option) => {
    const current = Array.isArray(currentAnswer) ? currentAnswer : []
    const updated = current.includes(option)
      ? current.filter((o) => o !== option)
      : [...current, option]
    handleAnswer(updated)
  }

  const handleSaveCase = async () => {
    setSubmitting(true)
    setError(null)
    try {
      const evidenceVal = Array.isArray(answers.evidence)
        ? answers.evidence.join(', ')
        : (answers.evidence || '')

      const payload = {
        title: `${answers.company_name || 'Unknown'} — ${answers.relief_sought || 'Dispute'}`,
        description: answers.problem_description || '',
        incident_date: answers.date_of_incident || '',
        claim_amount: parseFloat(answers.amount) || 0,
        category: 'consumer_complaint',
        location: answers.location || '',
        complainant_name: answers.complainant_name || '',
        company_name: answers.company_name || '',
        evidence: evidenceVal,
        relief_sought: answers.relief_sought || '',
        raw_data: {
          complainant_name: answers.complainant_name || '',
          company_name: answers.company_name || '',
          problem_description: answers.problem_description || '',
          amount: answers.amount || '',
          date_of_incident: answers.date_of_incident || '',
          state: answers.location || '',
          state_location: answers.location || '',
          evidence: evidenceVal,
          relief_sought: answers.relief_sought || '',
          product_category: 'consumer_complaint',
          jurisdiction: 'DISTRICT',
        },
      }

      const res = await fetch(`${API_BASE}/api/cases/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...getAuthHeader(),
        },
        body: JSON.stringify(payload),
      })

      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Failed to save case. Please try again.')
      }

      const saved = await res.json()
      navigate(`/legal-gps/${saved.id}`)
    } catch (err) {
      setError(err.message || 'Something went wrong. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleNext = () => {
    if (!canProceed()) return
    if (isLast) {
      handleSaveCase()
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
        <div className="absolute inset-0 backdrop-blur-[6px]" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#050505] via-[#050505]/70 to-[#050505]/40" />
      </motion.div>

      {/* Main Glassmorphic Panel Container */}
      <div className="flex-1 container relative z-10 py-12 lg:py-24" onKeyDown={handleKeyDown}>
        <div className="max-w-2xl mx-auto bg-white/[0.02] backdrop-blur-2xl border border-white/5 rounded-[2rem] p-6 md:p-12 shadow-[0_0_50px_rgba(0,0,0,0.5)] relative overflow-hidden">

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
                      const isSelected = currentAnswer === opt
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

          {/* Error Banner */}
          {error && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="mt-6 flex items-center gap-3 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3 text-red-400 text-sm font-medium"
            >
              <AlertCircle size={16} className="flex-shrink-0" />
              {error}
            </motion.div>
          )}

          {/* Navigation */}
          <div className="flex justify-between items-center pt-8 mt-10 border-t border-white/10">
            <button
              className={`flex items-center gap-2 font-semibold transition-all ${currentStep === 0 ? 'text-white/20 cursor-not-allowed' : 'text-neutral-400 hover:text-white'}`}
              onClick={handleBack}
              disabled={currentStep === 0}
            >
              <ArrowLeft size={18} />
              Back
            </button>

            <button
              id="intake-next-btn"
              className={`flex items-center gap-2 px-8 py-3.5 rounded-full font-bold transition-all ${
                !canProceed() || submitting
                  ? 'bg-white/5 text-white/30 cursor-not-allowed'
                  : 'bg-orange-500 text-white hover:bg-orange-400 hover:scale-105 shadow-[0_0_15px_rgba(249,115,22,0.4)]'
              }`}
              onClick={handleNext}
              disabled={!canProceed() || submitting}
            >
              {isLast ? (
                submitting ? (
                  <><Loader2 size={18} className="animate-spin" /> Saving Case...</>
                ) : (
                  <><CheckCircle2 size={18} /> Save Case</>
                )
              ) : (
                <>Continue <ArrowRight size={18} /></>
              )}
            </button>
          </div>

        </div>
      </div>
    </div>
  )
}
