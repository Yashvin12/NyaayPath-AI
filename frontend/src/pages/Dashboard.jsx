import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Plus,
  FileText,
  MapPin,
  Clock,
  ChevronRight,
  Inbox,
} from 'lucide-react'
import { getCases } from '../services/api.js'
import Button from '../components/ui/Button.jsx'
import Card from '../components/ui/Card.jsx'
import './Dashboard.css'

const STATUS_MAP = {
  in_progress: { label: 'In Progress', className: 'status--progress' },
  notice_sent: { label: 'Notice Sent', className: 'status--notice' },
  filed: { label: 'Filed', className: 'status--filed' },
  resolved: { label: 'Resolved', className: 'status--resolved' },
}

export default function Dashboard() {
  const [cases, setCases] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getCases()
      .then(setCases)
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="dashboard container">
      {/* Header */}
      <div className="dashboard__header">
        <div>
          <h1>My Cases</h1>
          <p>Track and manage your legal cases in one place.</p>
        </div>
        <Link to="/intake">
          <Button variant="primary" icon={Plus}>
            New Case
          </Button>
        </Link>
      </div>

      {/* Loading */}
      {loading && (
        <div className="dashboard__loading">
          {[1, 2].map((i) => (
            <div key={i} className="dashboard__skeleton" aria-hidden="true">
              <div className="skeleton-line skeleton-line--lg" />
              <div className="skeleton-line skeleton-line--md" />
              <div className="skeleton-line skeleton-line--sm" />
            </div>
          ))}
        </div>
      )}

      {/* Empty State */}
      {!loading && cases.length === 0 && (
        <motion.div
          className="dashboard__empty"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <div className="dashboard__empty-icon">
            <Inbox size={40} aria-hidden="true" />
          </div>
          <h3>No Cases Yet</h3>
          <p>Start your first case to get AI-powered legal guidance.</p>
          <Link to="/intake">
            <Button variant="primary" icon={Plus}>
              Start Your First Case
            </Button>
          </Link>
        </motion.div>
      )}

      {/* Case List */}
      {!loading && cases.length > 0 && (
        <div className="dashboard__grid">
          {cases.map((c, i) => (
            <motion.div
              key={c.id}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.1 }}
            >
              <Card hoverable padding="none" className="case-card">
                <div className="case-card__inner">
                  <div className="case-card__header">
                    <span className={`case-card__status ${STATUS_MAP[c.status]?.className || ''}`}>
                      {STATUS_MAP[c.status]?.label || c.status}
                    </span>
                    <span className="case-card__date">
                      <Clock size={12} aria-hidden="true" />
                      {new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(new Date(c.dateCreated))}
                    </span>
                  </div>

                  <h3 className="case-card__title">{c.title}</h3>

                  <div className="case-card__details">
                    <div className="case-card__detail">
                      <FileText size={14} aria-hidden="true" />
                      <span>{c.applicableLaw}</span>
                    </div>
                    <div className="case-card__detail">
                      <MapPin size={14} aria-hidden="true" />
                      <span>{c.jurisdiction}</span>
                    </div>
                  </div>

                  <div className="case-card__progress">
                    <div className="case-card__progress-info">
                      <span>Step {c.currentStep} of {c.totalSteps}</span>
                      <span className="case-card__amount">
                        ₹{new Intl.NumberFormat('en-IN').format(c.amount)}
                      </span>
                    </div>
                    <div className="case-card__progress-bar">
                      <div
                        className="case-card__progress-fill"
                        style={{ width: `${(c.currentStep / c.totalSteps) * 100}%` }}
                      />
                    </div>
                  </div>

                  <div className="case-card__actions">
                    <Link to={`/legal-gps/${c.id}`} className="case-card__link">
                      View Legal GPS <ChevronRight size={16} />
                    </Link>
                  </div>
                </div>
              </Card>
            </motion.div>
          ))}
        </div>
      )}
    </div>
  )
}
