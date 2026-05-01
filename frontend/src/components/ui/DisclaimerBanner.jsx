import { useState } from 'react'
import { Info, X } from 'lucide-react'
import './DisclaimerBanner.css'

export default function DisclaimerBanner() {
  const [visible, setVisible] = useState(true)

  if (!visible) return null

  return (
    <div className="disclaimer" role="alert" aria-live="polite">
      <div className="disclaimer__inner container">
        <Info size={16} className="disclaimer__icon" aria-hidden="true" />
        <p className="disclaimer__text">
          <strong>NyaayPath provides legal information, not legal advice.</strong>{' '}
          For advice specific to your situation, consult a qualified advocate.
        </p>
        <button
          className="disclaimer__close"
          onClick={() => setVisible(false)}
          aria-label="Dismiss disclaimer"
        >
          <X size={16} />
        </button>
      </div>
    </div>
  )
}
