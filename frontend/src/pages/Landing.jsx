import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  MessageSquareText,
  FileText,
  MapPin,
  Shield,
  Users,
  Clock,
  ArrowRight,
  Scale,
  CheckCircle2,
  Sparkles,
} from 'lucide-react'
import Button from '../components/ui/Button.jsx'
import Card from '../components/ui/Card.jsx'
import './Landing.css'

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  visible: (i = 0) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.1, duration: 0.5, ease: [0.16, 1, 0.3, 1] },
  }),
}

const FEATURES = [
  {
    icon: MessageSquareText,
    title: 'AI Legal Chat',
    desc: 'Describe your problem in plain language. Our AI identifies the law, your rights, and next steps — instantly.',
    color: 'primary',
  },
  {
    icon: FileText,
    title: 'Document Generator',
    desc: 'Generate legal notices and consumer complaints in proper court format, ready to file on eDaakhil.',
    color: 'accent',
  },
  {
    icon: MapPin,
    title: 'Legal GPS',
    desc: 'Step-by-step guidance through the entire legal process — from notice to hearing. Never feel lost.',
    color: 'success',
  },
]

const STEPS = [
  { num: '01', title: 'Tell Us What Happened', desc: 'Describe your issue in your own words. No legal jargon needed.' },
  { num: '02', title: 'Get Your Legal Roadmap', desc: 'AI analyzes your case, identifies applicable laws, and creates an action plan.' },
  { num: '03', title: 'Take Action', desc: 'Generate legal documents, file complaints, and track your case progress.' },
]

const STATS = [
  { value: '54M+', label: 'Cases pending in Indian courts' },
  { value: '92%', label: 'Civil problems get no legal help' },
  { value: '₹199', label: 'NyaayPath vs ₹10,000+ lawyer fees' },
  { value: '9+', label: 'Indian languages supported' },
]

export default function Landing() {
  return (
    <div className="landing">
      {/* ===== HERO ===== */}
      <section className="hero">
        <div className="hero__bg-pattern" aria-hidden="true" />
        <div className="hero__inner container">
          <motion.div
            className="hero__content"
            initial="hidden"
            animate="visible"
            variants={{ visible: { transition: { staggerChildren: 0.1 } } }}
          >
            <motion.div className="hero__badge" variants={fadeUp} custom={0}>
              <Sparkles size={14} aria-hidden="true" />
              <span>AI-Powered Legal Navigator</span>
            </motion.div>

            <motion.h1 className="hero__title" variants={fadeUp} custom={1}>
              Resolve Consumer Complaints{' '}
              <span className="hero__title-highlight">Without a Lawyer</span>
            </motion.h1>

            <motion.p className="hero__subtitle" variants={fadeUp} custom={2}>
              NyaayPath guides you through Indian consumer law step by step.
              Get free legal guidance, generate court-ready documents, and
              navigate the justice system — all in plain language.
            </motion.p>

            <motion.div className="hero__actions" variants={fadeUp} custom={3}>
              <Link to="/intake">
                <Button variant="primary" size="lg" icon={ArrowRight} iconPosition="right">
                  Start Your Case
                </Button>
              </Link>
              <Link to="/chat">
                <Button variant="outline" size="lg" icon={MessageSquareText}>
                  Ask AI a Question
                </Button>
              </Link>
            </motion.div>

            <motion.div className="hero__trust" variants={fadeUp} custom={4}>
              <Shield size={14} aria-hidden="true" />
              <span>Free to use · No signup required · Your data stays private</span>
            </motion.div>
          </motion.div>

          <motion.div
            className="hero__visual"
            initial={{ opacity: 0, scale: 0.95, x: 20 }}
            animate={{ opacity: 1, scale: 1, x: 0 }}
            transition={{ duration: 0.7, delay: 0.3, ease: [0.16, 1, 0.3, 1] }}
          >
            <div className="hero__card-stack">
              <div className="hero__mock-card hero__mock-card--1">
                <div className="hero__mock-avatar">
                  <Scale size={16} aria-hidden="true" />
                </div>
                <div className="hero__mock-text">
                  <div className="hero__mock-line hero__mock-line--title">Legal Analysis Complete</div>
                  <div className="hero__mock-line hero__mock-line--sm">Consumer Protection Act, 2019 — Section 2(10)</div>
                  <div className="hero__mock-line hero__mock-line--sm">Jurisdiction: District Commission</div>
                </div>
              </div>
              <div className="hero__mock-card hero__mock-card--2">
                <CheckCircle2 size={16} className="hero__mock-check" aria-hidden="true" />
                <span>Legal notice generated — ready to send</span>
              </div>
              <div className="hero__mock-card hero__mock-card--3">
                <div className="hero__mock-step">Step 3 of 6</div>
                <div className="hero__mock-progress">
                  <div className="hero__mock-progress-bar" />
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* ===== STATS BAR ===== */}
      <section className="stats" aria-label="Key statistics">
        <div className="stats__inner container">
          {STATS.map((stat, i) => (
            <motion.div
              key={stat.label}
              className="stats__item"
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1, duration: 0.5 }}
            >
              <span className="stats__value">{stat.value}</span>
              <span className="stats__label">{stat.label}</span>
            </motion.div>
          ))}
        </div>
      </section>

      {/* ===== FEATURES ===== */}
      <section className="features" id="features" aria-labelledby="features-title">
        <div className="features__inner container">
          <motion.div
            className="features__header"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 id="features-title">Everything You Need to Fight for Your Rights</h2>
            <p>From understanding the law to filing complaints — NyaayPath handles it all.</p>
          </motion.div>

          <div className="features__grid">
            {FEATURES.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 24 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.12, duration: 0.5 }}
              >
                <Card variant="default" padding="lg" hoverable className="feature-card">
                  <div className={`feature-card__icon feature-card__icon--${f.color}`}>
                    <f.icon size={24} aria-hidden="true" />
                  </div>
                  <h3 className="feature-card__title">{f.title}</h3>
                  <p className="feature-card__desc">{f.desc}</p>
                </Card>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* ===== HOW IT WORKS ===== */}
      <section className="how-it-works" aria-labelledby="how-title">
        <div className="how-it-works__inner container">
          <motion.div
            className="how-it-works__header"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 id="how-title">How It Works</h2>
            <p>Three simple steps. No legal knowledge required.</p>
          </motion.div>

          <div className="how-it-works__steps">
            {STEPS.map((step, i) => (
              <motion.div
                key={step.num}
                className="step-card"
                initial={{ opacity: 0, x: i % 2 === 0 ? -20 : 20 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.15, duration: 0.5 }}
              >
                <div className="step-card__num">{step.num}</div>
                <div className="step-card__content">
                  <h3>{step.title}</h3>
                  <p>{step.desc}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* ===== CTA ===== */}
      <section className="cta-section" aria-label="Get started">
        <div className="cta-section__inner container">
          <motion.div
            className="cta-section__card"
            initial={{ opacity: 0, scale: 0.96 }}
            whileInView={{ opacity: 1, scale: 1 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
          >
            <div className="cta-section__icon">
              <Users size={32} aria-hidden="true" />
            </div>
            <h2>Justice Should Not Be a Privilege</h2>
            <p>
              Every Indian citizen deserves access to legal remedies.
              NyaayPath makes the first step easy.
            </p>
            <div className="cta-section__actions">
              <Link to="/intake">
                <Button variant="accent" size="lg" icon={ArrowRight} iconPosition="right">
                  Start Your Case — Free
                </Button>
              </Link>
            </div>
            <div className="cta-section__help">
              <Clock size={14} aria-hidden="true" />
              <span>Takes less than 5 minutes</span>
            </div>
          </motion.div>
        </div>
      </section>
    </div>
  )
}
