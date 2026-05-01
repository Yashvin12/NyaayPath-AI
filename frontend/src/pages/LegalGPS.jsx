import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  CheckCircle2,
  Circle,
  Clock,
  ExternalLink,
  FileText,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import { getProcedureSteps } from '../services/api.js'
import Button from '../components/ui/Button.jsx'
import './LegalGPS.css'

const STATUS_ICON = {
  completed: CheckCircle2,
  current: Clock,
  upcoming: Circle,
}

const STATUS_CLASS = {
  completed: 'step--completed',
  current: 'step--current',
  upcoming: 'step--upcoming',
}

export default function LegalGPS() {
  const [steps, setSteps] = useState([])
  const [loading, setLoading] = useState(true)
  const [expandedStep, setExpandedStep] = useState(null)

  useEffect(() => {
    getProcedureSteps('case_001')
      .then((data) => {
        setSteps(data)
        // Auto-expand current step
        const currentIdx = data.findIndex((s) => s.status === 'current')
        if (currentIdx >= 0) setExpandedStep(currentIdx)
      })
      .finally(() => setLoading(false))
  }, [])

  const toggleStep = (idx) => {
    setExpandedStep((prev) => (prev === idx ? null : idx))
  }

  const completedCount = steps.filter((s) => s.status === 'completed').length

  return (
    <div className="gps container">
      {/* Header */}
      <div className="gps__header">
        <h1>Legal GPS</h1>
        <p>
          Your step-by-step guide through the legal process.
          Follow each step in order.
        </p>

        {/* Overall Progress */}
        {steps.length > 0 && (
          <div className="gps__overview">
            <div className="gps__overview-info">
              <span className="gps__overview-count">
                {completedCount} of {steps.length} steps completed
              </span>
              <span className="gps__overview-percent">
                {Math.round((completedCount / steps.length) * 100)}%
              </span>
            </div>
            <div className="gps__overview-bar">
              <div
                className="gps__overview-fill"
                style={{ width: `${(completedCount / steps.length) * 100}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Timeline */}
      <div className="gps__timeline" role="list">
        {steps.map((step, i) => {
          const Icon = STATUS_ICON[step.status]
          const isExpanded = expandedStep === i

          return (
            <motion.div
              key={step.step}
              className={`gps__step ${STATUS_CLASS[step.status]}`}
              initial={{ opacity: 0, x: -16 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.08, duration: 0.4 }}
              role="listitem"
            >
              {/* Timeline connector */}
              <div className="gps__connector">
                <div className={`gps__dot gps__dot--${step.status}`}>
                  <Icon size={16} aria-hidden="true" />
                </div>
                {i < steps.length - 1 && <div className="gps__line" />}
              </div>

              {/* Step Content */}
              <div className="gps__content">
                <button
                  className="gps__step-header"
                  onClick={() => toggleStep(i)}
                  aria-expanded={isExpanded}
                  aria-controls={`step-detail-${step.step}`}
                >
                  <div className="gps__step-title-row">
                    <span className="gps__step-num">Step {step.step}</span>
                    <h3 className="gps__step-title">{step.title}</h3>
                  </div>
                  {isExpanded ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
                </button>

                <p className="gps__step-desc">{step.description}</p>

                {/* Expanded Details */}
                {isExpanded && (
                  <motion.div
                    id={`step-detail-${step.step}`}
                    className="gps__details"
                    initial={{ opacity: 0, height: 0 }}
                    animate={{ opacity: 1, height: 'auto' }}
                    transition={{ duration: 0.25 }}
                  >
                    {/* Duration */}
                    {step.duration && (
                      <div className="gps__detail-row">
                        <Clock size={14} aria-hidden="true" />
                        <span>Duration: {step.duration}</span>
                      </div>
                    )}

                    {/* Deadline */}
                    {step.deadline && (
                      <div className="gps__detail-row gps__detail-row--warning">
                        <AlertTriangle size={14} aria-hidden="true" />
                        <span>{step.deadline}</span>
                      </div>
                    )}

                    {/* Documents Needed */}
                    {step.documentsNeeded?.length > 0 && (
                      <div className="gps__docs">
                        <span className="gps__docs-label">Documents Needed:</span>
                        <ul className="gps__docs-list">
                          {step.documentsNeeded.map((doc) => (
                            <li key={doc}>
                              <FileText size={12} aria-hidden="true" /> {doc}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Jurisdiction Rules */}
                    {step.rules?.length > 0 && (
                      <div className="gps__rules">
                        {step.rules.map((rule) => (
                          <div key={rule} className="gps__rule">{rule}</div>
                        ))}
                      </div>
                    )}

                    {/* Tips */}
                    {step.tips?.length > 0 && (
                      <div className="gps__tips">
                        <span className="gps__tips-label">💡 Tips for this step:</span>
                        <ul className="gps__tips-list">
                          {step.tips.map((tip) => (
                            <li key={tip}>{tip}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* Court Fee */}
                    {step.courtFee && (
                      <div className="gps__fee">
                        Court Fee: <strong>{step.courtFee}</strong>
                      </div>
                    )}

                    {/* External Link */}
                    {step.link && (
                      <a
                        href={step.link}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="gps__external-link"
                      >
                        <ExternalLink size={14} /> Open {new URL(step.link).hostname}
                      </a>
                    )}

                    {/* Generate Button */}
                    {step.canGenerate && (
                      <div className="gps__generate">
                        <Button variant="primary" size="sm" icon={FileText}>
                          Generate Document
                        </Button>
                      </div>
                    )}
                  </motion.div>
                )}
              </div>
            </motion.div>
          )
        })}
      </div>
    </div>
  )
}
