import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Sparkles, Scale, User, Copy, CheckCircle2, Info } from 'lucide-react'
import { chatService, SessionManager, MOCK_CHAT_SUGGESTIONS } from '../services/api.js'
import { IntakeSubmitter } from '../components/ui/IntakeSubmitter.jsx'
import { useAuth } from '../context/AuthContext'

export default function Chat() {
  const { openAuthModal } = useAuth()
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: `👋 **Namaste!** I'm NyaayPath, your AI legal navigator.\n\nTell me about your consumer issue in your own words, and I'll help you understand your legal rights, applicable laws, and next steps.\n\n_For example: "I bought a phone from Amazon and it stopped working. They won't refund me."_`,
      timestamp: new Date().toISOString(),
    },
  ])
  const [input, setInput] = useState('')
  const [isTyping, setIsTyping] = useState(false)
  const [copiedId, setCopiedId] = useState(null)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isTyping])

  const handleSend = async (text = input) => {
    const msg = text.trim()
    if (!msg || isTyping) return

    const userMessage = {
      id: `user_${Date.now()}`,
      role: 'user',
      content: msg,
      timestamp: new Date().toISOString(),
    }

    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setIsTyping(true)

    try {
      const currentSessionId = SessionManager.getId();
      const response = await chatService.sendMessage(msg, currentSessionId);
      
      if (response.session_id && !currentSessionId) {
        SessionManager.setId(response.session_id);
      }

      setMessages((prev) => [...prev, {
        id: response.conversation_id || `msg_${Date.now()}`,
        role: 'assistant',
        content: response.reply,
        timestamp: new Date().toISOString(),
        confidence: response.confidence,
        state: response.state,
        ui_hint: response.ui_hint,
        collected_data: response.collected_data || {}
      }]);
    } catch (error) {
      if (error.message === 'FREEMIUM_LIMIT_REACHED') {
        openAuthModal()
        // Remove the user message since it didn't go through
        setMessages((prev) => prev.filter(m => m.id !== userMessage.id))
      } else {
        setMessages((prev) => [
          ...prev,
          {
            id: `err_${Date.now()}`,
            role: 'assistant',
            content: '⚠️ Something went wrong. Please try again.',
            timestamp: new Date().toISOString(),
          },
        ])
      }
    } finally {
      setIsTyping(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleCopy = async (text, id) => {
    await navigator.clipboard.writeText(text)
    setCopiedId(id)
    setTimeout(() => setCopiedId(null), 2000)
  }

  const renderMarkdown = (text) => {
    // BUG FIX: Escape HTML entities first to prevent XSS before injecting HTML tags.
    // Without this, <script> tags in AI responses or user messages could be injected.
    const escaped = text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;')

    return escaped
      .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
      .replace(/\*(.*?)\*/g, '<em class="text-neutral-300">$1</em>')
      .replace(/_(.*?)_/g, '<em class="text-neutral-300">$1</em>')
      .replace(/\n/g, '<br />')
  }

  return (
    <div className="relative flex flex-col h-full w-full text-neutral-200 font-sans">
      
      {/* 1. Ambient Animated Background */}
      <motion.div 
        className="absolute inset-0 z-0 pointer-events-none"
        animate={{ scale: [1, 1.1, 1] }}
        transition={{ repeat: Infinity, duration: 8, ease: "easeInOut" }}
      >
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-orange-500/10 via-transparent to-transparent opacity-80" />
      </motion.div>
      <div className="absolute inset-0 z-0 bg-[radial-gradient(#ffffff_1px,transparent_1px)] [background-size:24px_24px] opacity-[0.03] pointer-events-none" />

      {/* The Chat Message Feed */}
      <div className="flex-1 overflow-y-auto w-full relative z-10 scrollbar-hide">
        <div className="w-full max-w-3xl mx-auto px-3 py-4 md:px-6 md:py-6 flex flex-col gap-4 md:gap-6">
          
          {/* 2. Floating Disclaimer Pill */}
          <div className="flex justify-center mb-6">
            <div className="bg-white/[0.03] backdrop-blur-md border border-white/10 rounded-full px-4 py-1.5 text-xs text-neutral-400 flex items-center gap-2 shadow-sm">
              <Info size={14} className="text-orange-500" />
              <span>NyaayPath AI provides legal information, not formal legal advice.</span>
            </div>
          </div>

          <AnimatePresence initial={false}>
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                className={`flex gap-4 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
                initial={{ opacity: 0, y: 15, scale: 0.98 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
                layout
              >
                {/* Avatar */}
                <div className="flex-shrink-0 mt-1">
                  {msg.role === 'assistant' ? (
                    <div className="w-10 h-10 rounded-full bg-[#111] flex items-center justify-center border border-orange-500/30 shadow-[0_0_15px_rgba(249,115,22,0.3)]">
                      <Scale size={18} className="text-orange-500" />
                    </div>
                  ) : (
                    <div className="w-10 h-10 rounded-full bg-white/10 flex items-center justify-center border border-white/5">
                      <User size={18} className="text-neutral-400" />
                    </div>
                  )}
                </div>

                {/* 3. Premium AI Message Bubble */}
                <div 
                  className={`max-w-[85%] ${
                    msg.role === 'assistant' 
                      ? 'bg-white/[0.02] backdrop-blur-xl border border-white/5 border-l-2 border-l-orange-500 rounded-2xl p-4 md:p-6 shadow-2xl relative overflow-hidden' 
                      : 'bg-white/10 rounded-2xl rounded-tr-none p-3 md:p-4 shadow-md border border-white/5'
                  }`}
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="font-semibold text-sm text-white">
                      {msg.role === 'assistant' ? 'NyaayPath' : 'You'}
                    </span>
                  </div>
                  <div
                    className={`leading-relaxed text-[15px] md:text-base ${msg.role === 'assistant' ? 'text-neutral-300' : 'text-white'}`}
                    dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.content) }}
                  />
                  
                  {msg.role === 'assistant' && msg.id !== 'welcome' && (
                    <div className="mt-4 pt-3 border-t border-white/10 flex flex-col gap-4">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          {msg.confidence && (
                            <span className="text-[10px] uppercase tracking-wider text-orange-500/80 font-bold bg-orange-500/10 px-2 py-1 rounded">
                              Confidence: {Math.round(msg.confidence * 100)}%
                            </span>
                          )}
                        </div>
                        <button
                          className="flex items-center gap-1.5 text-xs text-neutral-400 hover:text-white transition-colors bg-white/5 hover:bg-white/10 px-3 py-2 min-h-[44px] rounded-lg border border-white/5"
                          onClick={() => handleCopy(msg.content, msg.id)}
                          aria-label="Copy response"
                        >
                          {copiedId === msg.id ? (
                            <><CheckCircle2 size={13} className="text-green-500"/> Copied</>
                          ) : (
                            <><Copy size={13} /> Copy</>
                          )}
                        </button>
                      </div>
                      
                      {/* Show the Case Submitter if the AI has finished intake and reached GUIDANCE */}
                      {(msg.state === 'GUIDANCE' || msg.ui_hint === 'show_result') && msg.collected_data && (
                        <IntakeSubmitter extractedFacts={msg.collected_data} />
                      )}
                    </div>
                  )}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {/* Typing Indicator */}
          {isTyping && (
            <motion.div
              className="flex gap-4"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <div className="flex-shrink-0 mt-1 w-10 h-10 rounded-full bg-[#111] flex items-center justify-center border border-orange-500/30 shadow-[0_0_15px_rgba(249,115,22,0.3)]">
                <Scale size={18} className="text-orange-500" />
              </div>
              <div className="bg-white/[0.02] backdrop-blur-xl border border-white/5 border-l-2 border-l-orange-500 rounded-2xl p-4 flex items-center gap-1.5">
                <motion.div animate={{ opacity: [0.4, 1, 0.4] }} transition={{ repeat: Infinity, duration: 1.5, delay: 0 }} className="w-2 h-2 rounded-full bg-orange-500" />
                <motion.div animate={{ opacity: [0.4, 1, 0.4] }} transition={{ repeat: Infinity, duration: 1.5, delay: 0.2 }} className="w-2 h-2 rounded-full bg-orange-500" />
                <motion.div animate={{ opacity: [0.4, 1, 0.4] }} transition={{ repeat: Infinity, duration: 1.5, delay: 0.4 }} className="w-2 h-2 rounded-full bg-orange-500" />
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>
      {/* The Bottom Action Area (Input Box + Suggested Prompts) */}
      <div className="flex-none w-full pb-2 px-3 md:pb-4 md:px-6 z-20">
        <div className="w-full max-w-3xl mx-auto flex flex-col">
          
          {/* Kinetic 'Suggested Prompts' */}
          {messages.length === 1 && (
            <div className="flex flex-col w-full mx-auto mt-2 mb-4">
              <p className="text-xs font-semibold text-gray-400 tracking-wider mb-3 ml-1 uppercase flex items-center gap-2">
                <Sparkles size={12} className="text-orange-500" /> SUGGESTED PROMPTS
              </p>
              <div className="flex flex-wrap gap-3 justify-start">
                {MOCK_CHAT_SUGGESTIONS.map((s, index) => (
                  <motion.button
                    key={s}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1, duration: 0.4 }}
                    className="bg-white/[0.04] border border-white/10 text-neutral-200 px-4 py-2 min-h-[44px] rounded-xl text-[13px] md:text-sm hover:-translate-y-1 hover:border-orange-500/60 hover:shadow-[0_4px_15px_rgba(249,115,22,0.15)] transition-all duration-300 text-left"
                    onClick={() => handleSend(s)}
                  >
                    {s}
                  </motion.button>
                ))}
              </div>
            </div>
          )}

          {/* Input Box */}
          <div className="bg-white/[0.02] shadow-inner backdrop-blur-2xl border border-white/5 rounded-2xl p-2 md:p-3 shadow-[0_-10px_40px_rgba(0,0,0,0.5)] flex items-center gap-2 md:gap-3 transition-all duration-300 focus-within:border-orange-500/50 focus-within:shadow-[0_0_25px_rgba(249,115,22,0.1)]">
            <textarea
              ref={inputRef}
              className="flex-1 bg-transparent border-none outline-none text-white placeholder-neutral-500 resize-none py-3 px-3 md:px-4 max-h-32 text-base scrollbar-hide"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Describe your legal issue in your own words..."
              rows={1}
              disabled={isTyping}
            />
            <button
              className={`p-3 min-w-[44px] min-h-[44px] rounded-xl flex items-center justify-center transition-all ${
                input.trim() && !isTyping
                  ? 'bg-orange-500 text-white shadow-[0_0_15px_rgba(249,115,22,0.4)] hover:bg-orange-600'
                  : 'bg-white/5 text-neutral-500 cursor-not-allowed'
              }`}
              onClick={() => handleSend()}
              disabled={!input.trim() || isTyping}
            >
              <Send size={18} className={input.trim() && !isTyping ? 'ml-1' : ''} />
            </button>
          </div>
        </div>
        <div className="text-center mt-3">
          <p className="text-[10px] text-neutral-600">Press Enter to send · Shift+Enter for new line</p>
        </div>
      </div>
    </div>
  )
}
