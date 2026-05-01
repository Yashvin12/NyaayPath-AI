import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Sparkles, Scale, User, Copy, CheckCircle2 } from 'lucide-react'
import { sendChatMessage, MOCK_CHAT_SUGGESTIONS } from '../services/api.js'
import './Chat.css'

export default function Chat() {
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'assistant',
      content: `👋 **Namaste!** I'm NyaayPath, your AI legal navigator.

Tell me about your consumer issue in your own words, and I'll help you understand your legal rights, applicable laws, and next steps.

_For example: "I bought a phone from Amazon and it stopped working. They won't refund me."_`,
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
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/_(.*?)_/g, '<em>$1</em>')
      .replace(/\n/g, '<br />')
  }

  return (
    <div className="chat">
      {/* Messages Area */}
      <div className="chat__messages">
        <div className="chat__messages-inner container">
          <AnimatePresence initial={false}>
            {messages.map((msg) => (
              <motion.div
                key={msg.id}
                className={`chat__bubble chat__bubble--${msg.role}`}
                initial={{ opacity: 0, y: 12, scale: 0.97 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                transition={{ duration: 0.3, ease: [0.16, 1, 0.3, 1] }}
                layout
              >
                <div className="chat__bubble-avatar">
                  {msg.role === 'assistant' ? (
                    <Scale size={16} aria-hidden="true" />
                  ) : (
                    <User size={16} aria-hidden="true" />
                  )}
                </div>
                <div className="chat__bubble-content">
                  <div className="chat__bubble-header">
                    <span className="chat__bubble-name">
                      {msg.role === 'assistant' ? 'NyaayPath' : 'You'}
                    </span>
                  </div>
                  <div
                    className="chat__bubble-text"
                    dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.content) }}
                  />
                  {msg.role === 'assistant' && msg.confidence && (
                    <div className="chat__bubble-meta">
                      <span className="chat__confidence">
                        Confidence: {Math.round(msg.confidence * 100)}%
                      </span>
                      {msg.citations?.map((c) => (
                        <span key={c} className="chat__citation">{c}</span>
                      ))}
                    </div>
                  )}
                  {msg.role === 'assistant' && msg.id !== 'welcome' && (
                    <button
                      className="chat__copy-btn"
                      onClick={() => handleCopy(msg.content, msg.id)}
                      aria-label="Copy response"
                    >
                      {copiedId === msg.id ? (
                        <><CheckCircle2 size={13} /> Copied</>
                      ) : (
                        <><Copy size={13} /> Copy</>
                      )}
                    </button>
                  )}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {/* Typing Indicator */}
          {isTyping && (
            <motion.div
              className="chat__bubble chat__bubble--assistant"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <div className="chat__bubble-avatar">
                <Scale size={16} aria-hidden="true" />
              </div>
              <div className="chat__typing">
                <span className="chat__typing-dot" />
                <span className="chat__typing-dot" />
                <span className="chat__typing-dot" />
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Suggestions (only if no user messages) */}
      {messages.length === 1 && (
        <div className="chat__suggestions container">
          <p className="chat__suggestions-label">
            <Sparkles size={14} aria-hidden="true" /> Try asking…
          </p>
          <div className="chat__suggestions-list">
            {MOCK_CHAT_SUGGESTIONS.map((s) => (
              <button
                key={s}
                className="chat__suggestion"
                onClick={() => handleSend(s)}
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input Area */}
      <div className="chat__input-area">
        <div className="chat__input-inner container">
          <div className="chat__input-box">
            <textarea
              ref={inputRef}
              className="chat__textarea"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Describe your legal issue…"
              rows={1}
              aria-label="Type your message"
              spellCheck={true}
            />
            <button
              className="chat__send-btn"
              onClick={() => handleSend()}
              disabled={!input.trim() || isTyping}
              aria-label="Send message"
            >
              <Send size={18} />
            </button>
          </div>
          <p className="chat__input-hint">
            Press Enter to send · Shift+Enter for new line
          </p>
        </div>
      </div>
    </div>
  )
}
