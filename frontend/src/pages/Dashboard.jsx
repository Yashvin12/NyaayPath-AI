import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Plus, FileText, MapPin, Clock, ChevronRight, Inbox, Scroll, Trash2, Loader2 } from 'lucide-react'
import { getCases, deleteCase } from '../services/api.js'

export default function Dashboard() {
  const navigate = useNavigate()
  const [cases, setCases] = useState([])
  const [loading, setLoading] = useState(true)
  const [deletingId, setDeletingId] = useState(null)

  const handleDelete = async (e, caseId) => {
    e.preventDefault()
    e.stopPropagation()
    
    if (!window.confirm("Are you sure you want to permanently delete this case? This action cannot be undone.")) {
      return
    }

    setDeletingId(caseId)
    try {
      await deleteCase(caseId)
      // Remove from UI only after successful DB deletion (server-confirmed delete)
      setCases(cases.filter(c => c.id !== caseId))
    } catch (error) {
      alert(error.message || "Failed to delete case.")
    } finally {
      setDeletingId(null)
    }
  }

  useEffect(() => {
    getCases()
      .then(setCases)
      .finally(() => setLoading(false))
  }, [])

  const containerVariants = {
    hidden: { opacity: 0 },
    show: {
      opacity: 1,
      transition: { staggerChildren: 0.1 }
    }
  }

  const itemVariants = {
    hidden: { opacity: 0, y: 40, scale: 0.95 },
    show: {
      opacity: 1,
      y: 0,
      scale: 1,
      transition: { type: 'spring', stiffness: 100, damping: 15 }
    }
  }

  return (
    <div className="relative min-h-[calc(100vh-64px)] w-full overflow-hidden font-sans bg-[#050505] text-neutral-200 pb-24">
      
      {/* Cinematic Atmospheric Background */}
      <motion.div 
        className="absolute inset-0 z-0 pointer-events-none overflow-hidden"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 1.5 }}
      >
        <video
          className="absolute inset-0 w-full h-full object-cover -z-10"
          src="/startcase_video_v2.mp4"
          autoPlay
          muted
          loop
          playsInline
          aria-hidden="true"
        />
        {/* Layer 1: The Blur */}
        <div className="absolute inset-0 backdrop-blur-[4px]" />
        
        {/* Layer 2: The Dark Fade */}
        <div className="absolute inset-0 bg-gradient-to-br from-[#050505]/80 via-[#050505]/50 to-[#050505]/80" />
      </motion.div>

      <div className="container relative z-10 pt-12 lg:pt-16 max-w-7xl mx-auto px-4 lg:px-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 mb-12">
          <motion.div 
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5 }}
          >
            <h1 className="text-4xl md:text-5xl font-extrabold text-white tracking-tight mb-3">My Cases</h1>
            <p className="text-neutral-400 text-lg">Track and manage your legal cases in one place.</p>
          </motion.div>
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5 }}
          >
            <Link to="/intake" className="inline-block">
              <button className="flex items-center gap-2 bg-orange-500 text-white px-6 py-3.5 rounded-full font-bold hover:bg-orange-400 hover:scale-105 shadow-[0_0_20px_rgba(249,115,22,0.4)] transition-all">
                <Plus size={20} />
                New Case
              </button>
            </Link>
          </motion.div>
        </div>

        {/* Loading Skeletons */}
        {loading && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-white/[0.02] border border-white/5 rounded-2xl h-64 animate-pulse backdrop-blur-md" />
            ))}
          </div>
        )}

        {/* Empty State */}
        {!loading && (!Array.isArray(cases) || cases.length === 0) && (
          <motion.div
            className="flex flex-col items-center justify-center py-32 text-center bg-white/[0.01] border border-white/5 rounded-[2rem] backdrop-blur-md shadow-2xl"
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <div className="w-24 h-24 bg-orange-500/10 text-orange-500 rounded-full flex items-center justify-center mb-8 border border-orange-500/20 shadow-[0_0_30px_rgba(249,115,22,0.15)]">
              <Inbox size={48} aria-hidden="true" />
            </div>
            <h3 className="text-3xl font-bold text-white mb-4">No Cases Yet</h3>
            <p className="text-neutral-400 text-lg mb-10 max-w-md">You haven't filed any cases. Start your first case to get AI-powered legal guidance.</p>
            <Link to="/intake">
              <button className="flex items-center gap-2 bg-white/5 border border-white/10 text-white px-8 py-4 rounded-full font-bold hover:bg-white/10 hover:-translate-y-1 transition-all">
                <Plus size={20} />
                Start Your First Case
              </button>
            </Link>
          </motion.div>
        )}

        {/* Case List (The Glassmorphic Bento Grid) */}
        {!loading && Array.isArray(cases) && cases.length > 0 && (
          <motion.div 
            className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
            variants={containerVariants}
            initial="hidden"
            animate="show"
          >
            {cases.map((c) => {
              // Defensive fallbacks for missing backend data
              const safeDateStr = c.dateCreated || c.created_at || c.incident_date || new Date().toISOString();
              const safeDate = new Date(safeDateStr);
              const isValidDate = !isNaN(safeDate.getTime());
              const displayDate = isValidDate ? safeDate : new Date();

              const safeStatus = c.status || 'in_progress';
              const safeLaw = c.applicableLaw || 'Pending Analysis';
              const safeJurisdiction = c.jurisdiction || 'To be determined';
              const safeCurrentStep = c.currentStep || 1;
              const safeTotalSteps = c.totalSteps || 6;

              return (
              <Link to={`/legal-gps/${c.id}`} key={c.id} className="block group">
                <motion.div
                  variants={itemVariants}
                  className="relative bg-white/[0.02] backdrop-blur-2xl border border-white/10 border-t-white/20 rounded-2xl p-6 md:p-8 shadow-[0_8px_30px_rgb(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.05)] overflow-hidden cursor-pointer group-hover:-translate-y-2 group-hover:scale-[1.01] group-hover:border-orange-500/40 group-hover:shadow-[0_15px_40px_-10px_rgba(249,115,22,0.25)] transition-all duration-400 ease-out flex flex-col h-full"
                >
                  {/* Inner Shimmer */}
                  <div className="absolute inset-0 bg-gradient-to-br from-white/[0.05] to-transparent pointer-events-none" />

                  <div className="relative z-10 flex flex-col h-full">
                    <div className="flex justify-between items-start mb-6">
                      {/* Status Pill */}
                      <span className="bg-orange-500/10 border border-orange-500/30 text-orange-500 text-xs px-3.5 py-1.5 rounded-full flex items-center gap-2 font-bold tracking-wider uppercase shadow-[0_0_15px_rgba(249,115,22,0.1)]">
                        <span className="w-1.5 h-1.5 rounded-full bg-orange-500 animate-pulse" />
                        {safeStatus.replace('_', ' ')}
                      </span>
                      <div className="flex items-center gap-3">
                        <span className="flex items-center gap-1.5 text-neutral-500 text-xs font-semibold uppercase tracking-wider">
                          <Clock size={12} />
                          {new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(displayDate)}
                        </span>
                        <button
                          onClick={(e) => handleDelete(e, c.id)}
                          disabled={deletingId === c.id}
                          className="text-neutral-500 hover:text-red-400 hover:bg-red-500/10 p-1.5 rounded-md transition-colors"
                          aria-label="Delete Case"
                        >
                          {deletingId === c.id ? <Loader2 size={16} className="animate-spin text-red-400" /> : <Trash2 size={16} />}
                        </button>
                      </div>
                    </div>

                    <h3 className="text-xl md:text-2xl font-bold tracking-tight text-white mb-6 line-clamp-2">
                      {c.title}
                    </h3>

                    <div className="flex flex-col gap-3 mb-10 flex-1">
                      <div className="flex items-center gap-3 text-neutral-400 text-sm">
                        <FileText size={16} className="text-neutral-500 flex-shrink-0" />
                        <span className="truncate font-medium capitalize">{(c.category || 'Consumer Complaint').replace('_', ' ')}</span>
                      </div>
                      <div className="flex items-center gap-3 text-neutral-400 text-sm">
                        <MapPin size={16} className="text-neutral-500 flex-shrink-0" />
                        <span className="truncate font-medium">{c.location || 'Location not set'}</span>
                      </div>
                    </div>

                    <div className="pt-5 border-t border-white/10 flex items-center justify-between mt-auto gap-3">
                      <div className="flex flex-col">
                        <span className="text-[10px] text-neutral-500 uppercase tracking-widest font-bold mb-1">Claim Amount</span>
                        <span className="text-sm font-semibold text-neutral-300">
                          {c.claim_amount ? `₹${Number(c.claim_amount).toLocaleString('en-IN')}` : 'Not specified'}
                        </span>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={(e) => {
                            e.preventDefault()
                            navigate(`/document/complaint?caseId=${c.id}`)
                          }}
                          className="flex items-center gap-1.5 bg-orange-500/10 border border-orange-500/20 text-orange-400 hover:bg-orange-500/20 text-xs font-bold px-3 py-2 rounded-full transition-all"
                        >
                          <Scroll size={12} />
                          Draft
                        </button>
                        <div className="flex items-center font-bold text-orange-500 text-sm group-hover:text-orange-400 transition-colors">
                          Open
                          <ChevronRight size={16} className="ml-1 group-hover:translate-x-1 transition-transform" />
                        </div>
                      </div>
                    </div>
                  </div>
                </motion.div>
              </Link>
            )})}
          </motion.div>
        )}
      </div>
    </div>
  )
}
