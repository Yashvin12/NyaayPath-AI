import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ArrowRight, ArrowLeft, CheckCircle2, AlertCircle, Loader2,
  Sparkles, Scale, FileText, Brain, ShoppingBag, Home, AlertTriangle,
  Shield, Key, Briefcase, CreditCard, Heart, BookOpen, Users,
  Globe, HelpCircle,
} from 'lucide-react'

// ---------------------------------------------------------------------------
// Case Type Definitions — mirrors the backend workflow registry
// ---------------------------------------------------------------------------
const CASE_TYPES = [
  { key: 'CONSUMER_DISPUTE',      label: 'Consumer Dispute',      icon: ShoppingBag, color: 'orange',  description: 'Defective products, poor service, e-commerce fraud' },
  { key: 'PROPERTY_DISPUTE',      label: 'Property Dispute',      icon: Home,         color: 'amber',   description: 'Builder delays, RERA violations, title disputes' },
  { key: 'CRIMINAL_SCAM_FRAUD',   label: 'Scam / Fraud',          icon: AlertTriangle, color: 'red',    description: 'Online fraud, investment scams, cheating' },
  { key: 'CYBERCRIME',            label: 'Cybercrime',            icon: Shield,       color: 'red',     description: 'Hacking, data theft, online harassment' },
  { key: 'TENANCY_RENTAL',        label: 'Tenancy / Rental',      icon: Key,          color: 'teal',    description: 'Security deposit, illegal eviction, rent disputes' },
  { key: 'EMPLOYMENT_LABOUR',     label: 'Employment / Labour',   icon: Briefcase,    color: 'blue',    description: 'Salary disputes, wrongful termination, PF default', beta: true },
  { key: 'BANKING_FINANCIAL',     label: 'Banking / Financial',   icon: CreditCard,   color: 'indigo',  description: 'UPI fraud, account freeze, loan disputes', beta: true },
  { key: 'INSURANCE_DISPUTE',     label: 'Insurance Claims',      icon: FileText,     color: 'purple',  description: 'Claim rejection, partial settlement, mis-selling', beta: true },
  { key: 'MEDICAL_NEGLIGENCE',    label: 'Medical Negligence',    icon: Heart,        color: 'rose',    description: 'Wrong treatment, hospital overcharging', beta: true },
  { key: 'EDUCATION_DISPUTE',     label: 'Education Dispute',     icon: BookOpen,     color: 'yellow',  description: 'Fee refund, admission fraud, academic disputes', beta: true },
  { key: 'FAMILY_SUCCESSION',     label: 'Family & Succession',   icon: Users,        color: 'pink',    description: 'Inheritance disputes, family property division', beta: true },
  { key: 'GOVERNMENT_PUBLIC_RIGHTS', label: 'Government / RTI',   icon: Globe,        color: 'green',   description: 'RTI applications, government corruption', beta: true },
  { key: 'CONTRACT_TORT',         label: 'Contract & Tort',       icon: Scale,        color: 'neutral', description: 'Breach of contract, professional negligence', beta: true },
  { key: 'OTHER',                 label: 'Other',                 icon: HelpCircle,   color: 'neutral', description: 'Other legal matters not listed above', beta: true },
]

const COLOR_MAP = {
  orange:  'border-orange-500/40 bg-orange-500/5 text-orange-400',
  amber:   'border-amber-500/40 bg-amber-500/5 text-amber-400',
  red:     'border-red-500/40 bg-red-500/5 text-red-400',
  teal:    'border-teal-500/40 bg-teal-500/5 text-teal-400',
  blue:    'border-blue-500/40 bg-blue-500/5 text-blue-400',
  indigo:  'border-indigo-500/40 bg-indigo-500/5 text-indigo-400',
  purple:  'border-purple-500/40 bg-purple-500/5 text-purple-400',
  rose:    'border-rose-500/40 bg-rose-500/5 text-rose-400',
  yellow:  'border-yellow-500/40 bg-yellow-500/5 text-yellow-400',
  pink:    'border-pink-500/40 bg-pink-500/5 text-pink-400',
  green:   'border-green-500/40 bg-green-500/5 text-green-400',
  neutral: 'border-white/20 bg-white/[0.03] text-neutral-400',
}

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

// ---------------------------------------------------------------------------
// Step 0: CaseType Selector Grid
// ---------------------------------------------------------------------------
function CaseTypeSelector({ onSelect }) {
  const [selected, setSelected] = useState(null)

  const handleSelect = (caseType) => {
    setSelected(caseType.key)
    setTimeout(() => onSelect(caseType), 300)
  }

  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#050505] text-neutral-200 font-sans flex flex-col">
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[600px] h-[280px] bg-orange-500/[0.04] blur-[120px] rounded-full pointer-events-none" />

      <div className="relative z-10 max-w-5xl mx-auto w-full px-4 sm:px-6 py-12">
        <div className="text-center mb-10">
          <div className="inline-flex items-center gap-2 bg-orange-500/10 border border-orange-500/20 rounded-full px-4 py-1.5 text-orange-400 text-xs font-bold uppercase tracking-widest mb-4">
            <Sparkles size={12} /> Start Case
          </div>
          <h1 className="text-4xl font-extrabold text-white tracking-tight mb-3">What type of legal matter is this?</h1>
          <p className="text-neutral-400 text-base max-w-xl mx-auto">
            Select the category that best describes your issue. This routes your case to the correct legal workflow, forum, and document templates.
          </p>
        </div>

        <div className="space-y-6">
          {/* Beta notice for coming-soon categories */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
            {CASE_TYPES.filter(ct => !ct.beta).map((ct, i) => {
              const Icon = ct.icon
              const isSelected = selected === ct.key
              const colorCls = COLOR_MAP[ct.color] || COLOR_MAP.neutral

              return (
                <motion.button
                  key={ct.key}
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: i * 0.035, duration: 0.3 }}
                  onClick={() => handleSelect(ct)}
                  className={`relative flex flex-col items-start gap-3 p-4 rounded-2xl border text-left transition-all duration-200 group ${
                    isSelected
                      ? `${colorCls} scale-[1.02] shadow-lg`
                      : 'border-white/[0.07] bg-white/[0.02] hover:bg-white/[0.04] hover:border-white/15'
                  }`}
                >
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center border ${
                    isSelected ? colorCls : 'border-white/10 bg-white/[0.03] text-neutral-400'
                  } transition-all group-hover:scale-110`}>
                    <Icon size={16} />
                  </div>
                  <div>
                    <p className={`text-sm font-bold leading-snug ${ isSelected ? 'text-white' : 'text-neutral-200' }`}>
                      {ct.label}
                    </p>
                    <p className="text-[11px] text-neutral-500 mt-0.5 leading-snug">{ct.description}</p>
                  </div>
                  {isSelected && (
                    <motion.div
                      initial={{ scale: 0 }}
                      animate={{ scale: 1 }}
                      className="absolute top-2 right-2"
                    >
                      <CheckCircle2 size={14} className={`${colorCls.split(' ')[2]}`} />
                    </motion.div>
                  )}
                </motion.button>
              )
            })}
          </div>

          {/* Coming Soon Section */}
          <div>
            <div className="flex items-center gap-3 mb-3">
              <div className="flex-1 h-px bg-white/[0.06]" />
              <span className="inline-flex items-center gap-1.5 bg-amber-500/10 border border-amber-500/25 text-amber-400 text-[10px] font-bold uppercase tracking-widest px-3 py-1 rounded-full">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
                Beta — More Categories Coming Soon
              </span>
              <div className="flex-1 h-px bg-white/[0.06]" />
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
              {CASE_TYPES.filter(ct => ct.beta).map((ct, i) => {
                const Icon = ct.icon
                const isSelected = selected === ct.key
                const colorCls = COLOR_MAP[ct.color] || COLOR_MAP.neutral

                return (
                  <motion.button
                    key={ct.key}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: (i + 5) * 0.035, duration: 0.3 }}
                    onClick={() => handleSelect(ct)}
                    className={`relative flex flex-col items-start gap-3 p-4 rounded-2xl border text-left transition-all duration-200 group ${
                      isSelected
                        ? `${colorCls} scale-[1.02] shadow-lg`
                        : 'border-white/[0.07] bg-white/[0.02] hover:bg-white/[0.04] hover:border-white/15'
                    }`}
                  >
                    {/* Beta badge */}
                    <span className="absolute top-2 right-2 inline-flex items-center gap-1 bg-amber-500/10 border border-amber-500/25 text-amber-400/80 text-[9px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded-full">
                      Beta
                    </span>
                    <div className={`w-9 h-9 rounded-xl flex items-center justify-center border ${
                      isSelected ? colorCls : 'border-white/10 bg-white/[0.03] text-neutral-400'
                    } transition-all group-hover:scale-110`}>
                      <Icon size={16} />
                    </div>
                    <div>
                      <p className={`text-sm font-bold leading-snug ${ isSelected ? 'text-white' : 'text-neutral-200' }`}>
                        {ct.label}
                      </p>
                      <p className="text-[11px] text-neutral-500 mt-0.5 leading-snug">{ct.description}</p>
                    </div>
                    {isSelected && (
                      <motion.div
                        initial={{ scale: 0 }}
                        animate={{ scale: 1 }}
                        className="absolute bottom-2 right-2"
                      >
                        <CheckCircle2 size={14} className={`${colorCls.split(' ')[2]}`} />
                      </motion.div>
                    )}
                  </motion.button>
                )
              })}
            </div>
          </div>
        </div>

        <p className="text-center text-neutral-600 text-xs mt-8">
          Not sure? Choose <strong className="text-neutral-400">Other</strong> and our AI will classify your case automatically.
        </p>
      </div>
    </div>
  )
}


// ---------------------------------------------------------------------------
// Inline Classification Banner
// ---------------------------------------------------------------------------
function ClassificationBanner({ classification, isLoading }) {
  if (isLoading) {
    return (
      <motion.div
        initial={{ opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-6 flex items-center gap-3 bg-indigo-500/[0.06] border border-indigo-500/20 rounded-xl px-4 py-3 text-indigo-400 text-sm font-medium"
      >
        <Brain size={15} className="animate-pulse" />
        <span>Analysing your case…</span>
      </motion.div>
    )
  }

  if (!classification) return null

  const confidenceColor = classification.confidence_score >= 70
    ? 'text-green-400 border-green-500/20 bg-green-500/[0.06]'
    : classification.confidence_score >= 40
      ? 'text-amber-400 border-amber-500/20 bg-amber-500/[0.06]'
      : 'text-red-400 border-red-500/20 bg-red-500/[0.06]'

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="mb-6 space-y-2"
    >
      {/* Main classification badge */}
      <div className={`flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium border ${confidenceColor}`}>
        <Sparkles size={14} />
        <span>
          Classified as <strong>{classification.case_type_label}</strong>
          <span className="text-xs opacity-70 ml-2">({classification.confidence_score}% confidence)</span>
        </span>
      </div>

      {/* Routing info pills */}
      <div className="flex flex-wrap gap-2">
        <span className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-widest text-neutral-500 bg-white/[0.03] border border-white/10 rounded-full px-3 py-1.5">
          <Scale size={10} /> {classification.legal_forum}
        </span>
        <span className="inline-flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-widest text-neutral-500 bg-white/[0.03] border border-white/10 rounded-full px-3 py-1.5">
          <FileText size={10} /> {classification.recommended_document_type}
        </span>
      </div>

      {/* Auto-filled notification */}
      {classification.auto_filled_count > 0 && (
        <div className="flex items-center gap-2 text-xs text-teal-400 font-medium">
          <CheckCircle2 size={12} />
          {classification.auto_filled_count} field{classification.auto_filled_count !== 1 ? 's' : ''} auto-filled from your description
        </div>
      )}
    </motion.div>
  )
}



// ---------------------------------------------------------------------------
// Main Intake Component
// ---------------------------------------------------------------------------
export default function Intake() {
  const navigate = useNavigate()
  const [currentStep, setCurrentStep] = useState(0)
  const [answers, setAnswers] = useState({})
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  // Step 0: CaseType selection
  const [selectedCaseType, setSelectedCaseType] = useState(null)

  // Classification state
  const [classification, setClassification] = useState(null)
  const [classifying, setClassifying] = useState(false)

  // ── Classify on first step completion ──────────────────────────────────
  const runClassification = useCallback(async (description) => {
    if (!description || description.trim().length < 10) return

    setClassifying(true)
    try {
      const res = await fetch(`${API_BASE}/api/intake/classify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
        body: JSON.stringify({ message: description }),
      })

      if (!res.ok) {
        console.warn('Classification failed, continuing without it')
        return
      }

      const data = await res.json()

      // Count how many fields were auto-filled
      const autoFilled = data.auto_filled_fields || {}
      let autoFilledCount = 0
      const newAnswers = {}

      // Map classified fields to intake question IDs
      const fieldMapping = {
        opposite_party: 'company_name',
        complainant_name: 'complainant_name',
        amount_involved: 'amount',
        incident_date: 'date_of_incident',
        location: 'location',
        desired_resolution: 'relief_sought',
      }

      for (const [classField, intakeField] of Object.entries(fieldMapping)) {
        const val = autoFilled[classField]
        if (val && String(val).trim()) {
          newAnswers[intakeField] = val
          autoFilledCount++
        }
      }

      // Map evidence/documents
      if (autoFilled.available_documents && autoFilled.available_documents.length > 0) {
        newAnswers.evidence = autoFilled.available_documents
        autoFilledCount++
      }

      // Apply auto-filled answers (only fill empty fields)
      setAnswers((prev) => {
        const merged = { ...prev }
        for (const [key, value] of Object.entries(newAnswers)) {
          if (!merged[key] || String(merged[key]).trim() === '') {
            merged[key] = value
          }
        }
        return merged
      })

      setClassification({ ...data, auto_filled_count: autoFilledCount })
    } catch (err) {
      console.warn('Classification error:', err)
    } finally {
      setClassifying(false)
    }
  }, [])

  // Show category selector until a case type is chosen
  if (!selectedCaseType) {
    return (
      <CaseTypeSelector
        onSelect={(caseType) => {
          setSelectedCaseType(caseType)
          setAnswers((prev) => ({ ...prev, _case_type: caseType.key }))
        }}
      />
    )
  }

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

  // ── Save case ─────────────────────────────────────────────────────────
  const handleSaveCase = async () => {
    setSubmitting(true)
    setError(null)
    try {
      const evidenceVal = Array.isArray(answers.evidence)
        ? answers.evidence.join(', ')
        : (answers.evidence || '')

      // Prefer the user-selected case type; fall back to AI classifier
      const caseType = selectedCaseType?.key || classification?.case_type || 'CONSUMER_DISPUTE'
      const caseLabel = selectedCaseType?.label || classification?.case_type_label || 'Consumer Dispute'

      const payload = {
        title: `${answers.company_name || 'Unknown'} — ${answers.relief_sought || 'Dispute'}`,
        description: answers.problem_description || '',
        incident_date: answers.date_of_incident || '',
        claim_amount: parseFloat(answers.amount) || 0,
        category: caseType,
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
          product_category: caseType,
          jurisdiction: 'DISTRICT',
          // Classification metadata
          case_type: caseType,
          case_type_label: caseLabel,
          legal_forum: classification?.legal_forum || '',
          applicable_law: classification?.applicable_law || '',
          recommended_template: classification?.recommended_template || 'consumer_complaint',
          recommended_document_type: classification?.recommended_document_type || 'Consumer Complaint',
          workflow_type: classification?.workflow_type || 'consumer_complaint_flow',
          classification_confidence: classification?.confidence_score || 0,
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

    // When leaving step 0 (problem_description), trigger classification
    if (currentStep === 0 && !classification && !classifying) {
      runClassification(answers.problem_description)
    }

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
          <div className="text-xs font-bold text-neutral-500 uppercase tracking-widest mb-6">
            Step {currentStep + 1} of {questions.length}
          </div>

          {/* Classification Banner — shows after step 1 */}
          {currentStep > 0 && (
            <ClassificationBanner classification={classification} isLoading={classifying} />
          )}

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
