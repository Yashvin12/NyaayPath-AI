/**
 * Landing.jsx — NyaayPath
 *
 * SKILL: design_system.skill → tokens, Playfair Display, orange accent
 * SKILL: ui_layout.skill     → full-viewport hero, z-index stack
 * SKILL: interaction.skill   → video autoplay, muted, loop, playsInline
 * SKILL: animation.skill     → slow zoom on video, content fade-in stagger
 */

import { useState, useRef, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence, useScroll, useTransform, useInView, animate } from 'framer-motion'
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
  ChevronRight,
} from 'lucide-react'
import Button from '../components/ui/Button.jsx'
import Card from '../components/ui/Card.jsx'
import './Landing.css'

/* ── Framer Motion variants ── */
const contentReveal = {
  hidden: {},
  visible: { transition: { staggerChildren: 0.13, delayChildren: 0.2 } },
}
const item = {
  hidden:   { opacity: 0, y: 28 },
  visible:  { opacity: 1, y: 0, transition: { duration: 0.7, ease: [0.16, 1, 0.3, 1] } },
}

/* ── Page Data ── */
const REACTIVE_FEATURES = [
  {
    id: 'chat',
    icon: MessageSquareText,
    prompt: '"My landlord refused to return my ₹40,000 security deposit. What can I do?"',
    title: 'AI Legal Chat',
    desc: 'Describe your problem in plain language. AI identifies the law and your rights instantly.',
    mockAction: 'Analyzing Consumer Protection Act, 2019...',
    mockResult: 'Under Section 2(7) of the CPA, you are a consumer. Withholding a deposit without cause is an "unfair trade practice." You can send a legal notice demanding the amount within 15 days.',
    color: 'primary',
  },
  {
    id: 'doc',
    icon: FileText,
    prompt: '"I need to send a legal notice to the landlord for the ₹40,000 deposit."',
    title: 'Document Generator',
    desc: 'Generate legal notices and consumer complaints in proper court format, ready to file.',
    mockAction: 'Drafting Legal Notice...',
    mockResult: '[DRAFTED NOTICE]\nSubject: Notice for refund of security deposit of ₹40,000.\n\nUnder instructions from my client, I hereby serve you with the following notice...\n\n[Action: Ready to Print or e-File]',
    color: 'accent',
  },
  {
    id: 'gps',
    icon: MapPin,
    prompt: '"The 15 days have passed and the landlord ignored the notice. Now what?"',
    title: 'Legal GPS',
    desc: 'Step-by-step guidance from notice to hearing. Never feel lost in the legal system again.',
    mockAction: 'Updating Legal Roadmap...',
    mockResult: 'Step 1: Notice Served (Complete)\nStep 2: File complaint on eDaakhil (Pending)\n\nRequired Documents: Rent Agreement, Payment Receipts, Copy of Notice.\nEstimated Court Fee: ₹100.',
    color: 'success',
  },
]

const WindowHeader = () => (
  <div className="bg-[#6D8196] h-10 flex items-center px-4 relative shrink-0">
    <div className="flex gap-1.5">
      <div className="w-3 h-3 rounded-full bg-red-400"></div>
      <div className="w-3 h-3 rounded-full bg-yellow-400"></div>
      <div className="w-3 h-3 rounded-full bg-green-400"></div>
    </div>
    <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
      <span className="text-white text-xs font-semibold tracking-wider">NyaayPath AI - Console</span>
    </div>
  </div>
);

const HORIZONTAL_STEPS = [
  { 
    num: '01', 
    title: 'Contextual Intake', 
    subtitle: 'Tell Us Your Story.',
    desc: 'Chat naturally with our AI in your preferred language via the Web or WhatsApp. Our agent uses Bhashini for real-time translation and extracts key facts like incident dates and claim amounts.',
    ui: (
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-sm h-96 flex flex-col overflow-hidden text-sm relative border border-white/20">
        <WindowHeader />
        <div className="p-5 flex-1 flex flex-col gap-4 bg-white">
          <div className="self-end bg-[#F3F4F6] p-3 rounded-2xl text-[#4A4A4A] rounded-tr-none shadow-sm max-w-[85%]">
            I bought a defective fridge and the store won't refund me.
          </div>
          <div className="self-start bg-white p-3 rounded-2xl text-[#4A4A4A] rounded-tl-none border border-gray-200 shadow-sm max-w-[90%] leading-relaxed relative">
            I understand. To help you file a consumer complaint, could you tell me the date of purchase and the amount you paid?
          </div>
        </div>
      </div>
    )
  },
  { 
    num: '02', 
    title: 'RAG-Powered Analysis', 
    subtitle: 'Smart Legal Roadmap.',
    desc: 'Our AI Engine scans thousands of legal chunks from the Consumer Protection Act 2019 via a Pinecone Vector Database. It identifies the exact law that applies to your case and calculates your jurisdiction.',
    ui: (
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-sm h-96 flex flex-col overflow-hidden text-[#4A4A4A] relative border border-white/20">
        <WindowHeader />
        {/* Scanning Status Bar */}
        <div className="bg-[#F3F4F6] border-b border-gray-200 py-2 px-4 flex items-center gap-2 text-xs font-semibold text-[#6D8196]">
          <motion.div 
            animate={{ rotate: 360 }} 
            transition={{ repeat: Infinity, duration: 2, ease: "linear" }}
            className="w-3 h-3 border-2 border-[#6D8196] border-t-transparent rounded-full"
          />
          Scanning Pinecone Vector DB...
        </div>
        <div className="p-5 flex-1 relative flex flex-col overflow-hidden">
          <div className="font-serif text-xl font-bold border-b border-gray-200 pb-3 mb-3 text-center text-[#4A4A4A]">Consumer Protection Act, 2019</div>
          <div className="flex-1 opacity-40 text-xs leading-loose blur-[1px]">
            (1) This Act may be called the Consumer Protection Act, 2019.<br/><br/>
            (2) It extends to the whole of India except the State of Jammu and Kashmir.<br/><br/>
            (3) It shall come into force on such date as the Central Government may, by notification, appoint...
          </div>
          <motion.div 
            className="absolute top-1/2 left-5 right-5 bg-emerald-50 shadow-[0_0_20px_rgba(16,185,129,0.3)] border border-emerald-200 rounded-lg p-4 z-10"
            initial={{ y: 20, opacity: 0, scale: 0.95 }}
            whileInView={{ y: 0, opacity: 1, scale: 1 }}
            transition={{ delay: 0.3 }}
          >
            <div className="text-emerald-600 font-bold text-sm mb-2 flex items-center gap-1">
              <CheckCircle2 size={16} /> Match Found
            </div>
            <div className="font-mono text-xs leading-relaxed text-[#4A4A4A]">
              <span className="bg-emerald-200/50 text-emerald-800 font-bold px-1 rounded">Section 2(10): Defect</span> means any fault, imperfection or shortcoming in the quality, quantity, potency, purity or standard...
            </div>
          </motion.div>
          {/* Scanning line animation */}
          <motion.div 
            className="absolute left-0 right-0 h-[3px] bg-emerald-400/50 shadow-[0_0_15px_#34d399]"
            animate={{ top: ['0%', '100%', '0%'] }}
            transition={{ repeat: Infinity, duration: 2.5, ease: 'linear' }}
          />
        </div>
      </div>
    )
  },
  { 
    num: '03', 
    title: 'Document & Guide', 
    subtitle: 'File with Confidence.',
    desc: "Generate professional consumer complaints and legal notices in PDF format. Use our 'Legal GPS' to follow a step-by-step roadmap for eDaakhil filing and courtroom preparation.",
    ui: (
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl h-96 flex flex-col overflow-hidden relative border border-white/20">
        <WindowHeader />
        <div className="flex flex-1 p-6 gap-6 items-center justify-center bg-gray-50/50">
          {/* PDF Preview */}
          <div className="w-[45%] bg-white rounded-lg shadow-md border border-gray-200 p-5 flex flex-col text-[10px] text-[#4A4A4A] h-full relative">
            <div className="text-center font-bold mb-4 leading-tight text-xs">BEFORE THE DISTRICT CONSUMER DISPUTES REDRESSAL FORUM</div>
            <div className="mb-4 text-center">COMPLAINT NO. _____ OF 2024</div>
            <div className="flex gap-2 mb-4">
              <div className="w-1/2 h-2 bg-gray-200 rounded" />
              <div className="w-1/4 h-2 bg-gray-200 rounded" />
            </div>
            <div className="w-full h-2 bg-gray-100 rounded mb-2" />
            <div className="w-full h-2 bg-gray-100 rounded mb-2" />
            <div className="w-full h-2 bg-gray-100 rounded mb-2" />
            <div className="w-3/4 h-2 bg-gray-100 rounded mb-6" />
            
            <div className="mt-auto self-end bg-gray-100 text-[#4A4A4A] px-3 py-1.5 rounded-md border border-gray-200 flex items-center gap-1 font-semibold text-xs">
              <FileText size={12} /> View PDF
            </div>
          </div>
          {/* Checklist */}
          <div className="w-[50%] flex flex-col justify-center bg-white p-5 rounded-xl shadow-sm border border-gray-100 h-full">
            <div className="text-sm font-bold text-[#6D8196] mb-4 uppercase tracking-wide">Success Checklist</div>
            <div className="flex flex-col gap-4">
              <div className="flex items-center gap-3 text-sm font-medium text-[#4A4A4A]">
                <div className="w-5 h-5 rounded-full flex items-center justify-center border bg-emerald-500 border-emerald-500">
                  <CheckCircle2 size={12} color="white" />
                </div>
                Legal Notice Sent
              </div>
              <div className="flex items-center gap-3 text-sm font-medium text-[#4A4A4A]">
                <div className="w-5 h-5 rounded-full flex items-center justify-center border bg-emerald-500 border-emerald-500">
                  <CheckCircle2 size={12} color="white" />
                </div>
                Complaint PDF Generated
              </div>
              <div className="flex items-center gap-3 text-sm font-medium text-[#4A4A4A]/50">
                <div className="w-5 h-5 rounded-full flex items-center justify-center border border-gray-300">
                </div>
                Upload to eDaakhil
                <button className="ml-auto bg-[#6D8196] hover:bg-[#5A6E82] text-white text-xs px-3 py-1.5 rounded-md shadow-[0_0_12px_rgba(109,129,150,0.5)] transition-all flex items-center gap-1 font-semibold">
                  File Now <ChevronRight size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    )
  },
]

function HorizontalScrollSteps() {
  const targetRef = useRef(null)
  const { scrollYProgress } = useScroll({ target: targetRef })
  const x = useTransform(scrollYProgress, [0, 1], ["0%", "-66.6%"])

  return (
    <section ref={targetRef} className="relative h-[300vh] bg-[#CBCBCB]" aria-labelledby="how-title">
      <div className="sticky top-0 h-[100dvh] overflow-hidden flex items-center">
        <motion.div style={{ x }} className="flex w-[300vw]">
          {HORIZONTAL_STEPS.map((step, i) => (
            <div key={step.num} className="w-screen h-[100dvh] flex flex-col md:flex-row items-center justify-center p-6 md:p-24 gap-6 md:gap-12">
              {/* Text Content */}
              <div className="flex-1 max-w-xl pl-6 md:pl-0 flex flex-col justify-center">
                <div className="text-[100px] md:text-[180px] font-bold text-[#E8742C] opacity-20 leading-none mb-2 md:mb-4 font-display relative -left-4">
                  {step.num}
                </div>
                <h2 className="text-[#6D8196] font-bold text-sm md:text-lg mb-2 md:mb-3 uppercase tracking-widest">{step.title}</h2>
                <h3 className="text-[#4A4A4A] text-4xl md:text-6xl font-display font-bold mb-4 md:mb-6 leading-tight">{step.subtitle}</h3>
                <p className="text-[#4A4A4A] text-base md:text-2xl leading-relaxed opacity-90 line-clamp-4 md:line-clamp-none">
                  {step.desc}
                </p>
              </div>
              
              {/* UI Visual */}
              <div className="flex-1 flex justify-center items-center w-full transform scale-[0.85] md:scale-100 origin-center md:origin-center mt-[-20px] md:mt-0">
                {step.ui}
              </div>
            </div>
          ))}
        </motion.div>
      </div>
    </section>
  )
}

const STATS = [
  { num: 54, suffix: 'M+', label: 'Cases pending in Indian courts' },
  { num: 92, suffix: '%',  label: 'Civil problems get no legal help' },
  { num: 199, prefix: '₹', label: 'vs ₹10,000+ in lawyer fees' },
  { num: 9, suffix: '+',   label: 'Indian languages supported' },
]

function AnimatedStat({ numValue, prefix = '', suffix = '' }) {
  const [count, setCount] = useState(0)
  const ref = useRef(null)
  const isInView = useInView(ref, { once: true, margin: "-50px" })

  useEffect(() => {
    if (isInView) {
      const controls = animate(0, numValue, {
        duration: 2.5,
        ease: "easeOut",
        onUpdate(v) {
          setCount(Math.floor(v))
        }
      })
      return () => controls.stop()
    }
  }, [isInView, numValue])

  return <span ref={ref}>{prefix}{count}{suffix}</span>
}

/* ══════════════════════════════════════════════════════════════
   COMPONENT
══════════════════════════════════════════════════════════════ */
export default function Landing() {
  const [activeFeature, setActiveFeature] = useState(REACTIVE_FEATURES[0].id)
  const currentFeature = REACTIVE_FEATURES.find(f => f.id === activeFeature)

  return (
    <div className="landing">

      {/* ══════════════════════════════════════════
          HERO — Cinematic full-viewport video background
          Layer order (bottom → top):
            [0] <video>   position:absolute  z-index:0
            [1] .overlay  position:absolute  z-index:1  (dark gradient)
            [2] .grain    position:absolute  z-index:2  (noise texture)
            [3] .content  position:relative  z-index:3
      ═══════════════════════════════════════════ */}
      <section className="hero" aria-label="Hero">

        {/* Layer 0 — Background video */}
        <video
          className="hero__video"
          src="/background.mp4"
          autoPlay
          muted
          loop
          playsInline
          aria-hidden="true"
        />

        {/* Layer 1 — Dark gradient overlay for text legibility */}
        <div className="hero__overlay" aria-hidden="true" />

        {/* Layer 2 — Subtle film-grain texture */}
        <div className="hero__grain" aria-hidden="true" />

        {/* Layer 3 — Foreground content */}
        <div className="hero__inner container">
          <motion.div
            className="hero__content"
            initial="hidden"
            animate="visible"
            variants={contentReveal}
          >
            {/* Tagline badge */}
            <motion.div className="hero__badge" variants={item}>
              <Sparkles size={13} aria-hidden="true" />
              <span>AI-Powered Legal Navigator</span>
            </motion.div>

            {/* Main heading — Playfair Display, large + italic accent */}
            <motion.h1 className="hero__title" variants={item}>
              Justice Within{' '}
              <em className="hero__title-em">Every Reach</em>
            </motion.h1>

            {/* Sub-copy */}
            <motion.p className="hero__subtitle" variants={item}>
              NyaayPath guides you through Indian consumer law — step by step.
              Free legal guidance, court-ready documents, and zero jargon.
            </motion.p>

            {/* CTAs */}
            <motion.div className="hero__actions" variants={item}>
              <Link to="/intake" className="hero__cta-primary" aria-label="Start your case for free">
                Start Your Case — Free
                <ArrowRight size={16} aria-hidden="true" />
              </Link>
              <Link to="/chat" className="hero__cta-ghost" aria-label="Ask the AI a legal question">
                <MessageSquareText size={16} aria-hidden="true" />
                Ask AI a Question
              </Link>
            </motion.div>

            {/* Trust micro-line */}
            <motion.div className="hero__trust" variants={item}>
              <Shield size={12} aria-hidden="true" />
              <span>Free to use &nbsp;·&nbsp; No signup required &nbsp;·&nbsp; Your data stays private</span>
            </motion.div>
          </motion.div>
        </div>

        {/* Scroll indicator */}
        <div className="hero__scroll-hint" aria-hidden="true">
          <div className="hero__scroll-line" />
        </div>
      </section>

      {/* ══════════════════════════════════════════
          STATS BAR
      ═══════════════════════════════════════════ */}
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
              <span className="stats__value">
                <AnimatedStat numValue={stat.num} prefix={stat.prefix} suffix={stat.suffix} />
              </span>
              <span className="stats__label">{stat.label}</span>
            </motion.div>
          ))}
        </div>
      </section>

      {/* ══════════════════════════════════════════
          REACTIVE FEATURE SHOWCASE (Startup-grade Interactive Terminal)
      ═══════════════════════════════════════════ */}
      <section className="relative w-full bg-[#0A0A0A] py-24 sm:py-32 overflow-hidden font-sans" id="features" aria-labelledby="features-title">
        {/* Ambient Glow */}
        <motion.div 
          className="absolute inset-0 z-0 flex items-center justify-center pointer-events-none"
          animate={{ scale: [1, 1.05, 1] }}
          transition={{ repeat: Infinity, duration: 8, ease: "easeInOut" }}
        >
          <div className="w-[800px] h-[800px] bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-[#F97316]/10 via-transparent to-transparent opacity-80" />
        </motion.div>

        <div className="container relative z-10 mx-auto px-4 md:px-6">
          <motion.div
            className="text-center mb-16"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
          >
            <h2 id="features-title" className="text-4xl md:text-5xl lg:text-5xl font-extrabold tracking-tight bg-gradient-to-b from-white to-white/70 bg-clip-text text-transparent mb-4">
              Everything You Need to Fight for Your Rights
            </h2>
            <p className="text-neutral-400 text-lg md:text-xl leading-relaxed max-w-2xl mx-auto">
              From understanding the law to filing complaints — NyaayPath handles it all in real-time.
            </p>
          </motion.div>

          <div className="features__split">
            {/* Left Column: Interactive Prompts */}
            <div className="features__prompts">
              {REACTIVE_FEATURES.map((f, i) => (
                <motion.button
                  key={f.id}
                  className={`feature-prompt ${activeFeature === f.id ? 'feature-prompt--active' : ''}`}
                  onClick={() => setActiveFeature(f.id)}
                  onMouseEnter={() => setActiveFeature(f.id)}
                  initial={{ opacity: 0, x: -20 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: i * 0.1, duration: 0.5 }}
                  aria-pressed={activeFeature === f.id}
                >
                  <div className={`feature-prompt__icon feature-prompt__icon--${f.color}`}>
                    <f.icon size={20} aria-hidden="true" />
                  </div>
                  <div className="feature-prompt__content">
                    <h3 className="feature-prompt__title">{f.title}</h3>
                    <p className="feature-prompt__desc">{f.desc}</p>
                  </div>
                </motion.button>
              ))}
            </div>

            {/* Right Column: Reactive App Window */}
            <motion.div
              className="features__window-wrapper"
              initial={{ opacity: 0, scale: 0.95 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
            >
              <div className="bg-white/[0.03] backdrop-blur-2xl border border-white/10 rounded-[2rem] shadow-2xl overflow-hidden relative shadow-[inset_0_1px_1px_rgba(255,255,255,0.1)] flex flex-col h-[440px]">
                <div className="features__window-header">
                  <div className="features__window-dots">
                    <span /> <span /> <span />
                  </div>
                  <div className="features__window-title">NyaayPath AI Agent</div>
                </div>
                <div className="features__window-body">
                  <AnimatePresence mode="wait">
                    <motion.div
                      key={currentFeature.id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      exit={{ opacity: 0, y: -10 }}
                      transition={{ duration: 0.3 }}
                      className="features__window-content"
                    >
                      <div className="features__window-prompt">
                        <span className="features__window-user">User:</span> {currentFeature.prompt}
                      </div>
                      <div className="features__window-action">
                        <Sparkles size={14} className="features__window-sparkle" />
                        {currentFeature.mockAction}
                      </div>
                      <div className="features__window-result">
                        {currentFeature.mockResult}
                      </div>
                    </motion.div>
                  </AnimatePresence>
                </div>
              </div>
              {/* Glow handled by section ambient background */}
            </motion.div>
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════
          HOW IT WORKS (Sticky Horizontal Scroll)
      ═══════════════════════════════════════════ */}
      <HorizontalScrollSteps />

      {/* ══════════════════════════════════════════
          CTA: Premium Glassmorphic Section
      ═══════════════════════════════════════════ */}
      <section className="relative w-full bg-[#0A0A0A] py-24 sm:py-32 flex items-center justify-center overflow-hidden font-sans" aria-label="Get started">
        {/* Ambient Glow */}
        <motion.div 
          className="absolute inset-0 z-0 flex items-center justify-center pointer-events-none"
          animate={{ scale: [1, 1.05, 1] }}
          transition={{ repeat: Infinity, duration: 8, ease: "easeInOut" }}
        >
          <div className="w-[800px] h-[800px] bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-[#F97316]/15 via-transparent to-transparent opacity-80" />
        </motion.div>

        <div className="container relative z-10 px-4 md:px-6 max-w-4xl mx-auto">
          <motion.div
            className="bg-white/[0.03] backdrop-blur-2xl border border-white/10 rounded-[2rem] shadow-2xl overflow-hidden relative shadow-[inset_0_1px_1px_rgba(255,255,255,0.1)] p-10 md:p-16 flex flex-col items-center text-center"
            initial={{ opacity: 0, y: 40 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.7, ease: 'easeOut' }}
          >
            {/* Top Badge */}
            <div className="bg-[#F97316]/10 border border-[#F97316]/20 px-4 py-2 rounded-full mb-8 flex items-center justify-center">
              <Users size={18} className="text-[#F97316]" />
            </div>

            {/* Typography */}
            <h2 className="text-4xl md:text-5xl lg:text-6xl font-extrabold tracking-tight bg-gradient-to-b from-white to-white/70 bg-clip-text text-transparent mb-6">
              Justice Should Not Be a Privilege
            </h2>
            <p className="text-neutral-400 text-lg md:text-xl leading-relaxed max-w-2xl mx-auto mb-10">
              Every Indian citizen deserves access to legal remedies. NyaayPath makes the first step easy — and free.
            </p>

            {/* Hyper-Interactive Button */}
            <Link to="/intake" className="group bg-[#F97316] text-white font-semibold rounded-xl px-8 py-4 flex items-center justify-center gap-2 transition-all duration-300 relative overflow-hidden hover:-translate-y-1 hover:scale-[1.02] hover:shadow-[0_10px_40px_-10px_rgba(249,115,22,0.6)] before:absolute before:inset-0 before:-translate-x-full hover:before:translate-x-[150%] before:transition-transform before:duration-[1.5s] before:bg-gradient-to-r before:from-transparent before:via-white/30 before:to-transparent">
              <span className="relative z-10 text-lg">Start Your Case — Free</span>
              <ArrowRight size={20} className="relative z-10 transition-transform duration-300 group-hover:translate-x-1" aria-hidden="true" />
            </Link>

            {/* Trust Footer */}
            <div className="text-neutral-500 text-sm flex items-center gap-2 justify-center mt-6">
              <Clock size={16} strokeWidth={1.5} aria-hidden="true" />
              <span>Takes less than 5 minutes</span>
            </div>
          </motion.div>
        </div>
      </section>

    </div>
  )
}
