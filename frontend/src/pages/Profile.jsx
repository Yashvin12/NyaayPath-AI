import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../hooks/useLanguage';
import { getCases } from '../services/api';
import { Shield, Clock, FileText, ChevronRight, Activity, Calendar, Globe, Check } from 'lucide-react';
import { Link } from 'react-router-dom';

export default function Profile() {
  const { user, logout } = useAuth();
  const { t, language, setLanguage, syncFromServer, supportedLanguages } = useLanguage();
  const [cases, setCases] = useState([]);
  const [loading, setLoading] = useState(true);
  const [langSaved, setLangSaved] = useState(false);

  // Sync language from DB on mount — DB takes priority over localStorage on authenticated sessions
  useEffect(() => {
    if (user?.preferred_language) {
      syncFromServer(user.preferred_language);
    }
  }, [user?.preferred_language, syncFromServer]);

  useEffect(() => {
    getCases()
      .then(data => setCases(data))
      .catch(err => console.error('Failed to load cases', err))
      .finally(() => setLoading(false));
  }, []);

  /**
   * Handle language selection: update context (localStorage) immediately,
   * then persist the new preference to the backend.
   */
  const handleLanguageChange = async (lang) => {
    setLanguage(lang);
    setLangSaved(false);
    try {
      const token = localStorage.getItem('nyaaypath_token');
      if (token) {
        await fetch(`${import.meta.env.VITE_API_URL || 'http://localhost:8000'}/api/auth/preferences`, {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`,
          },
          body: JSON.stringify({ preferred_language: lang }),
        });
      }
      setLangSaved(true);
      setTimeout(() => setLangSaved(false), 2500);
    } catch (err) {
      // Language already switched locally — backend sync is best-effort
      console.warn('[Profile] Failed to sync language preference to backend:', err);
    }
  };

  const stats = [
    { label: t('profile.total_cases'), value: user?.total_cases || 0, icon: FileText, color: 'text-blue-400', bg: 'bg-blue-400/10' },
    { label: t('profile.active_cases'), value: cases.filter(c => c.status !== 'resolved').length, icon: Activity, color: 'text-orange-500', bg: 'bg-orange-500/10' },
    {
      // BUG FIX: new Date(null) = epoch, new Date(undefined) = Invalid Date (throws on toLocaleDateString).
      // Guard against null/undefined created_at to avoid a crash here.
      label: t('profile.member_since'),
      value: user?.created_at
        ? new Date(user.created_at).toLocaleDateString('en-US', { month: 'short', year: 'numeric' })
        : 'N/A',
      icon: Calendar, color: 'text-emerald-400', bg: 'bg-emerald-400/10'
    }
  ];

  const containerVariants = {
    hidden: { opacity: 0 },
    show: { opacity: 1, transition: { staggerChildren: 0.1 } }
  };

  const itemVariants = {
    hidden: { opacity: 0, y: 20 },
    show: { opacity: 1, y: 0 }
  };

  return (
    <div className="relative min-h-[calc(100vh-64px)] w-full overflow-hidden font-sans bg-[#050505] text-neutral-200 pb-24 pt-12">
      {/* Premium Background */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[400px] bg-orange-500/10 blur-[120px] rounded-full pointer-events-none" />

      <div className="container relative z-10 max-w-5xl mx-auto px-4 lg:px-8">

        {/* Header Section */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col md:flex-row md:items-end justify-between gap-6 mb-12"
        >
          <div className="flex items-center gap-6">
            <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-white/10 to-white/5 border border-white/10 flex items-center justify-center text-3xl font-bold text-orange-500 shadow-[0_0_30px_rgba(249,115,22,0.15)]">
              {user?.name ? user.name.charAt(0).toUpperCase() : '?'}
            </div>
            <div>
              <h1 className="text-3xl md:text-4xl font-extrabold text-white tracking-tight mb-1">
                {t('profile.welcome_back')}, {user?.name || 'User'}
              </h1>
              <p className="text-neutral-400 flex items-center gap-2">
                <Shield size={14} className="text-orange-500" />
                {user?.email} • {t('profile.premium_account')}
              </p>
            </div>
          </div>
          <button
            onClick={logout}
            className="px-6 py-2.5 rounded-full bg-white/5 hover:bg-red-500/10 text-neutral-300 hover:text-red-400 border border-white/10 hover:border-red-500/30 transition-all font-semibold text-sm"
          >
            {t('profile.sign_out')}
          </button>
        </motion.div>

        {/* Stats Bento Grid */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          animate="show"
          className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12"
        >
          {stats.map((stat, i) => (
            <motion.div
              key={i}
              variants={itemVariants}
              className="bg-white/[0.02] backdrop-blur-2xl border border-white/10 rounded-3xl p-6 flex items-center gap-5 shadow-[inset_0_1px_1px_rgba(255,255,255,0.05)]"
            >
              <div className={`w-12 h-12 rounded-2xl flex items-center justify-center ${stat.bg} ${stat.color}`}>
                <stat.icon size={24} />
              </div>
              <div>
                <p className="text-neutral-500 text-sm font-semibold uppercase tracking-wider mb-1">{stat.label}</p>
                <p className="text-3xl font-bold text-white">{stat.value}</p>
              </div>
            </motion.div>
          ))}
        </motion.div>

        {/* ─── Language Preference Section ───────────────────────────── */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="bg-white/[0.02] backdrop-blur-2xl border border-white/10 rounded-3xl overflow-hidden shadow-[0_8px_30px_rgb(0,0,0,0.4)] mb-8"
        >
          <div className="p-6 border-b border-white/10 flex items-center gap-3 bg-white/[0.01]">
            <div className="w-9 h-9 rounded-xl bg-orange-500/10 flex items-center justify-center">
              <Globe size={18} className="text-orange-500" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white">{t('profile.language_preference')}</h2>
              <p className="text-sm text-neutral-500 mt-0.5">{t('profile.language_subtitle')}</p>
            </div>
            {langSaved && (
              <span className="ml-auto flex items-center gap-1.5 text-emerald-400 text-sm font-semibold">
                <Check size={14} />
                {t('profile.language_saved')}
              </span>
            )}
          </div>

          <div className="p-6 flex flex-wrap gap-3">
            {Object.entries(supportedLanguages).map(([code, meta]) => {
              const isActive = language === code;
              return (
                <button
                  key={code}
                  id={`lang-btn-${code}`}
                  onClick={() => handleLanguageChange(code)}
                  aria-pressed={isActive}
                  className={[
                    'flex items-center gap-2.5 px-5 py-3 rounded-2xl border font-semibold text-sm transition-all duration-200',
                    isActive
                      ? 'bg-orange-500 border-orange-500 text-white shadow-[0_0_20px_rgba(249,115,22,0.3)]'
                      : 'bg-white/[0.03] border-white/10 text-neutral-300 hover:border-orange-500/40 hover:text-white hover:bg-white/[0.06]',
                  ].join(' ')}
                >
                  {isActive && <Check size={14} />}
                  <span>{meta.nativeLabel}</span>
                  {meta.nativeLabel !== meta.label && (
                    <span className={`text-xs ${isActive ? 'text-orange-100' : 'text-neutral-500'}`}>
                      ({meta.label})
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </motion.div>
        {/* ─────────────────────────────────────────────────────────────── */}

        {/* Case History Table */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="bg-white/[0.02] backdrop-blur-2xl border border-white/10 rounded-3xl overflow-hidden shadow-[0_8px_30px_rgb(0,0,0,0.4)]"
        >
          <div className="p-6 border-b border-white/10 flex items-center justify-between bg-white/[0.01]">
            <h2 className="text-xl font-bold text-white">{t('profile.recent_activity')}</h2>
            <Link to="/intake" className="text-orange-500 hover:text-orange-400 text-sm font-semibold flex items-center gap-1 transition-colors">
              {t('profile.new_case')} <ChevronRight size={16} />
            </Link>
          </div>

          <div className="divide-y divide-white/5">
            {loading ? (
              <div className="p-12 text-center text-neutral-500 animate-pulse">{t('profile.loading_cases')}</div>
            ) : cases.length === 0 ? (
              <div className="p-12 text-center">
                <p className="text-neutral-400 mb-4">{t('profile.no_case_history')}</p>
                <Link to="/intake" className="inline-block px-6 py-2 bg-orange-500/10 text-orange-500 border border-orange-500/20 rounded-full font-semibold hover:bg-orange-500 hover:text-white transition-all">
                  {t('dashboard.start_first_case')}
                </Link>
              </div>
            ) : (
              cases.map((c) => (
                <Link
                  key={c.id}
                  to={`/legal-gps/${c.id}`}
                  className="flex items-center justify-between p-6 hover:bg-white/[0.04] transition-colors group cursor-pointer"
                >
                  <div className="flex items-center gap-4">
                    <div className="w-10 h-10 rounded-xl bg-white/5 border border-white/10 flex items-center justify-center text-neutral-400 group-hover:text-orange-500 group-hover:border-orange-500/30 transition-all">
                      <FileText size={20} />
                    </div>
                    <div>
                      <h3 className="text-white font-semibold mb-1 group-hover:text-orange-400 transition-colors">{c.title}</h3>
                      <p className="text-sm text-neutral-500 flex items-center gap-2">
                        <Clock size={12} /> {new Date(c.created_at || c.dateCreated).toLocaleDateString()}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="bg-white/5 text-neutral-300 text-xs px-3 py-1 rounded-full border border-white/10 capitalize font-medium">
                      {c.status.replace('_', ' ')}
                    </span>
                    <ChevronRight size={20} className="text-neutral-600 group-hover:text-orange-500 transition-colors transform group-hover:translate-x-1" />
                  </div>
                </Link>
              ))
            )}
          </div>
        </motion.div>

      </div>
    </div>
  );
}
