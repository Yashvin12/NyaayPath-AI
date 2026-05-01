import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  FileText,
  AlertCircle,
} from 'lucide-react'
import { MOCK_INTAKE_QUESTIONS, submitIntake } from '../services/api.js'
import Button from '../components/ui/Button.jsx'
import './Intake.css'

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

  // === Result Screen ===
  if (result) {
    return (
      <div className="intake container">
        <motion.div
          className="intake__result"
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4 }}
        >
          <div className="intake__result-icon">
            <CheckCircle2 size={40} aria-hidden="true" />
          </div>
          <h2>Case Analysis Complete</h2>
          <p className="intake__result-subtitle">
            Here's what NyaayPath found for your case:
          </p>

          <div className="intake__result-grid">
            <div className="intake__result-card">
              <span className="intake__result-label">Issue Type</span>
              <span className="intake__result-value">
                {result.analysis.issueType.replace('_', ' ')}
              </span>
            </div>
            <div className="intake__result-card">
              <span className="intake__result-label">Applicable Law</span>
              <span className="intake__result-value">{result.analysis.applicableLaw}</span>
            </div>
            <div className="intake__result-card">
              <span className="intake__result-label">Jurisdiction</span>
              <span className="intake__result-value">{result.analysis.jurisdiction}</span>
            </div>
            <div className="intake__result-card">
              <span className="intake__result-label">Court Fee</span>
              <span className="intake__result-value">{result.analysis.courtFee}</span>
            </div>
            <div className="intake__result-card">
              <span className="intake__result-label">Limitation Period</span>
              <span className="intake__result-value intake__result-value--ok">
                <CheckCircle2 size={14} /> {result.analysis.daysRemaining} days remaining
              </span>
            </div>
            <div className="intake__result-card">
              <span className="intake__result-label">Confidence</span>
              <span className="intake__result-value">
                {Math.round(result.analysis.confidenceScore * 100)}%
              </span>
            </div>
          </div>

          <div className="intake__result-actions">
            <Button
              variant="primary"
              size="lg"
              icon={FileText}
              onClick={() => navigate('/document/complaint')}
            >
              Generate Complaint
            </Button>
            <Button
              variant="outline"
              size="lg"
              icon={ArrowRight}
              iconPosition="right"
              onClick={() => navigate('/legal-gps')}
            >
              View Legal GPS
            </Button>
          </div>
        </motion.div>
      </div>
    )
  }

  // === Question Flow ===
  return (
    <div className="intake container" onKeyDown={handleKeyDown}>
      {/* Progress Bar */}
      <div className="intake__progress" role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
        <div className="intake__progress-bar" style={{ width: `${progress}%` }} />
      </div>
      <div className="intake__progress-label">
        Step {currentStep + 1} of {questions.length}
      </div>

      {/* Question */}
      <div className="intake__question-area">
        <AnimatePresence mode="wait">
          <motion.div
            key={question.id}
            className="intake__question"
            initial={{ opacity: 0, x: 40 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -40 }}
            transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
          >
            <h2 className="intake__question-text">{question.question}</h2>

            {/* --- Input Types --- */}
            {question.type === 'free_text' && (
              <textarea
                className="intake__input intake__textarea"
                value={currentAnswer}
                onChange={(e) => handleAnswer(e.target.value)}
                placeholder={question.placeholder}
                rows={4}
                autoFocus
                aria-label={question.question}
              />
            )}

            {question.type === 'text' && (
              <input
                type="text"
                className="intake__input"
                value={currentAnswer}
                onChange={(e) => handleAnswer(e.target.value)}
                placeholder={question.placeholder}
                autoFocus
                aria-label={question.question}
                autoComplete="off"
              />
            )}

            {question.type === 'number' && (
              <div className="intake__number-wrap">
                {question.prefix && (
                  <span className="intake__number-prefix">{question.prefix}</span>
                )}
                <input
                  type="number"
                  className="intake__input"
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
                className="intake__input"
                value={currentAnswer}
                onChange={(e) => handleAnswer(e.target.value)}
                autoFocus
                aria-label={question.question}
              />
            )}

            {question.type === 'choice' && (
              <div className="intake__choices" role="radiogroup" aria-label={question.question}>
                {question.options.map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    className={`intake__choice ${currentAnswer === opt ? 'intake__choice--selected' : ''}`}
                    onClick={() => handleAnswer(opt)}
                    role="radio"
                    aria-checked={currentAnswer === opt}
                  >
                    <span className="intake__choice-radio" />
                    {opt}
                  </button>
                ))}
              </div>
            )}

            {question.type === 'checklist' && (
              <div className="intake__choices" role="group" aria-label={question.question}>
                {question.options.map((opt) => {
                  const checked = Array.isArray(currentAnswer) && currentAnswer.includes(opt)
                  return (
                    <button
                      key={opt}
                      type="button"
                      className={`intake__choice ${checked ? 'intake__choice--selected' : ''}`}
                      onClick={() => handleChecklistToggle(opt)}
                      role="checkbox"
                      aria-checked={checked}
                    >
                      <span className="intake__choice-check">
                        {checked && <CheckCircle2 size={14} />}
                      </span>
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
      <div className="intake__nav">
        <Button
          variant="ghost"
          icon={ArrowLeft}
          onClick={handleBack}
          disabled={currentStep === 0}
        >
          Back
        </Button>
        <Button
          variant="primary"
          icon={isLast ? CheckCircle2 : ArrowRight}
          iconPosition="right"
          onClick={handleNext}
          disabled={!canProceed()}
          loading={submitting}
        >
          {isLast ? 'Analyze My Case' : 'Continue'}
        </Button>
      </div>
    </div>
  )
}
