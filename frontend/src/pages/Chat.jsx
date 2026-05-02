import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Sparkles, Scale, User, Copy, CheckCircle2, Info } from 'lucide-react'
import { sendChatMessage, MOCK_CHAT_SUGGESTIONS } from '../services/api.js'

export default function Chat() {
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
      const response = await sendChatMessage(msg)
      setMessages((prev) => [...prev, response])
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          role: 'assistant',
          content: '⚠️ Something went wrong. Please try again.',
          timestamp: new Date().toISOString(),
        },
      ])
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
    return text
      .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
      .replace(/\*(.*?)\*/g, '<em class="text-neutral-300">$1</em>')
      .replace(/_(.*?)_/g, '<em class="text-neutral-300">$1</em>')
      .replace(/\n/g, '<br />')
  }

  return (
    <div className="relative flex flex-col h-[calc(100vh-64px)] bg-[#050505] overflow-hidden text-neutral-200 font-sans">
      
      {/* 1. Ambient Animated Background */}
      <motion.div 
        className="absolute inset-0 z-0 pointer-events-none"
        animate={{ scale: [1, 1.1, 1] }}
        transition={{ repeat: Infinity, duration: 8, ease: "easeInOut" }}
      >
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-orange-500/10 via-transparent to-transparent opacity-80" />
      </motion.div>
      <div className="absolute inset-0 z-0 bg-[radial-gradient(#ffffff_1px,transparent_1px)] [background-size:24px_24px] opacity-[0.03] pointer-events-none" />

      {/* Main Chat Feed */}
      <div className="flex-1 overflow-y-auto px-4 pt-8 pb-40 relative z-10 scrollbar-hide">
        <div className="max-w-3xl mx-auto flex flex-col gap-6">
          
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
                      ? 'bg-white/[0.02] backdrop-blur-xl border border-white/5 border-l-2 border-l-orange-500 rounded-2xl p-6 shadow-2xl relative overflow-hidden' 
                      : 'bg-white/10 rounded-2xl rounded-tr-none p-4 shadow-md border border-white/5'
                  }`}
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="font-semibold text-sm text-white">
                      {msg.role === 'assistant' ? 'NyaayPath' : 'You'}
                    </span>
                  </div>
                  <div
                    className={`leading-relaxed ${msg.role === 'assistant' ? 'text-neutral-300' : 'text-white'}`}
                    dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.content) }}
                  />
                  
                  {msg.role === 'assistant' && msg.id !== 'welcome' && (
                    <div className="mt-4 pt-3 border-t border-white/10 flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        {msg.confidence && (
                          <span className="text-[10px] uppercase tracking-wider text-orange-500/80 font-bold bg-orange-500/10 px-2 py-1 rounded">
                            Confidence: {Math.round(msg.confidence * 100)}%
                          </span>
                        )}
                      </div>
                      <button
                        className="flex items-center gap-1.5 text-xs text-neutral-400 hover:text-white transition-colors bg-white/5 hover:bg-white/10 px-3 py-1.5 rounded-lg border border-white/5"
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

      {/* 5. Floating Input Console & Suggestions */}
      <div className="absolute bottom-6 left-1/2 -translate-x-1/2 w-full max-w-3xl px-4 z-20">
        
        {/* 4. Kinetic 'Suggested Prompts' */}
        {messages.length === 1 && (
          <div className="mt-8 mb-4">
            <p className="text-xs font-semibold text-neutral-500 mb-3 ml-2 uppercase tracking-widest flex items-center gap-2">
              <Sparkles size={12} className="text-orange-500" /> Suggested Prompts
            </p>
            <div className="flex flex-wrap gap-2">
              {MOCK_CHAT_SUGGESTIONS.map((s, index) => (
                <motion.button
                  key={s}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.1, duration: 0.4 }}
                  className="bg-white/[0.04] border border-white/10 text-neutral-200 px-4 py-2 rounded-xl text-sm hover:-translate-y-1 hover:border-orange-500/60 hover:shadow-[0_4px_15px_rgba(249,115,22,0.15)] transition-all duration-300 text-left"
                  onClick={() => handleSend(s)}
                >
                  {s}
                </motion.button>
              ))}
            </div>
          </div>
        )}

        {/* Input Box */}
        <div className="bg-white/[0.02] shadow-inner backdrop-blur-2xl border border-white/5 rounded-2xl p-2 shadow-[0_-10px_40px_rgba(0,0,0,0.5)] flex items-center gap-3 transition-all duration-300 focus-within:border-orange-500/50 focus-within:shadow-[0_0_25px_rgba(249,115,22,0.1)]">
          <textarea
            ref={inputRef}
            className="flex-1 bg-transparent border-none outline-none text-white placeholder-neutral-500 resize-none py-3 px-4 max-h-32 text-sm md:text-base scrollbar-hide"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type your legal issue..."
            rows={1}
            spellCheck={true}
          />
          <button
            className="bg-orange-500 text-white p-3 rounded-full hover:scale-105 hover:bg-orange-400 disabled:cursor-not-allowed transition-all shadow-[0_0_15px_rgba(249,115,22,0.4)] flex-shrink-0 mr-1"
            onClick={() => handleSend()}
            disabled={!input.trim() || isTyping}
            aria-label="Send message"
          >
            <Send size={18} className={input.trim() ? "translate-x-0.5 -translate-y-0.5" : ""} />
          </button>
        </div>
        <div className="text-center mt-3">
          <p className="text-[10px] text-neutral-600">Press Enter to send · Shift+Enter for new line</p>
        </div>
      </div>
    </div>
  )
}
