/**
 * NyaayPath — EditCaseModal
 *
 * Shared modal for editing 9 case fields in-place.
 * Used by both DocumentPreview and LegalGPS.
 */
import { useState, useEffect, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  X, Save, Loader2, AlertCircle, CheckCircle2, Edit3,
  User, Building2, FileText, DollarSign, Calendar,
  MapPin, Scale, Paperclip, Tag,
} from 'lucide-react'
import { updateCase } from '../../services/api'
import './EditCaseModal.css'

const CASE_TYPES = [
  { key: 'CONSUMER_DISPUTE',         label: 'Consumer Dispute' },
  { key: 'PROPERTY_DISPUTE',         label: 'Property Dispute' },
  { key: 'CRIMINAL_SCAM_FRAUD',      label: 'Scam / Fraud' },
  { key: 'CYBERCRIME',               label: 'Cybercrime' },
  { key: 'TENANCY_RENTAL',           label: 'Tenancy / Rental' },
  { key: 'EMPLOYMENT_LABOUR',        label: 'Employment / Labour' },
  { key: 'BANKING_FINANCIAL',        label: 'Banking / Financial' },
  { key: 'INSURANCE_DISPUTE',        label: 'Insurance Claims' },
  { key: 'MEDICAL_NEGLIGENCE',       label: 'Medical Negligence' },
  { key: 'EDUCATION_DISPUTE',        label: 'Education Dispute' },
  { key: 'FAMILY_SUCCESSION',        label: 'Family & Succession' },
  { key: 'GOVERNMENT_PUBLIC_RIGHTS', label: 'Government / RTI' },
  { key: 'CONTRACT_TORT',            label: 'Contract & Tort' },
  { key: 'OTHER',                    label: 'Other' },
]
const RELIEF_OPTIONS = ['Full Refund', 'Replacement', 'Compensation', 'Other']
const EVIDENCE_OPTIONS = ['Bill/Invoice', 'Photos', 'Email/Chat screenshots', 'Warranty card', 'None of these']

function parseEvidence(v) {
  if (!v) return []
  if (Array.isArray(v)) return v
  return v.split(',').map((s) => s.trim()).filter(Boolean)
}

function Field({ icon: Icon, label, children, error }) {
  return (
    <div className="ecm-field">
      <label className="ecm-label">
        {Icon && <Icon size={12} className="ecm-label-icon" />}{label}
      </label>
      {children}
      {error && <p className="ecm-field-error"><AlertCircle size={11} />{error}</p>}
    </div>
  )
}

export default function EditCaseModal({ caseData, onSave, onClose }) {
  const [form, setForm] = useState({
    complainant_name: caseData?.complainant_name || '',
    company_name:     caseData?.company_name || '',
    description:      caseData?.description || caseData?.raw_data?.problem_description || '',
    claim_amount:     String(caseData?.claim_amount || ''),
    incident_date:    caseData?.incident_date || '',
    location:         caseData?.location || '',
    relief_sought:    caseData?.relief_sought || '',
    evidence:         parseEvidence(caseData?.evidence),
    category:         caseData?.category || 'CONSUMER_DISPUTE',
  })
  const [errors, setErrors]     = useState({})
  const [saving, setSaving]     = useState(false)
  const [saveError, setSaveError] = useState(null)
  const [saved, setSaved]       = useState(false)
  const [isDirty, setIsDirty]   = useState(false)

  const set = useCallback((field, value) => {
    setForm((p) => ({ ...p, [field]: value }))
    setErrors((p) => ({ ...p, [field]: null }))
    setIsDirty(true)
  }, [])

  const toggleEvidence = (opt) => {
    setForm((p) => {
      const next = p.evidence.includes(opt)
        ? p.evidence.filter((o) => o !== opt)
        : [...p.evidence, opt]
      return { ...p, evidence: next }
    })
    setErrors((p) => ({ ...p, evidence: null }))
    setIsDirty(true)
  }

  const handleClose = useCallback(() => {
    if (isDirty && !saved) {
      if (!window.confirm('You have unsaved changes. Close anyway?')) return
    }
    onClose()
  }, [isDirty, saved, onClose])

  useEffect(() => {
    const h = (e) => { if (e.key === 'Escape') handleClose() }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [handleClose])

  const validate = () => {
    const e = {}
    if (!form.complainant_name.trim() || form.complainant_name.trim().length < 2) e.complainant_name = 'Minimum 2 characters'
    if (!form.company_name.trim() || form.company_name.trim().length < 2) e.company_name = 'Minimum 2 characters'
    if (!form.description.trim() || form.description.trim().length < 10) e.description = 'Minimum 10 characters'
    if (!form.claim_amount || isNaN(Number(form.claim_amount)) || Number(form.claim_amount) <= 0) e.claim_amount = 'Enter a valid amount > ₹0'
    if (!form.incident_date) e.incident_date = 'Required'
    if (!form.location.trim()) e.location = 'Required'
    if (!form.relief_sought) e.relief_sought = 'Select one'
    if (!form.evidence.length) e.evidence = 'Select at least one'
    setErrors(e)
    return Object.keys(e).length === 0
  }

  const handleSave = async () => {
    if (!validate()) return
    setSaving(true)
    setSaveError(null)
    try {
      const updated = await updateCase(caseData.id, {
        complainant_name: form.complainant_name.trim(),
        company_name:     form.company_name.trim(),
        description:      form.description.trim(),
        claim_amount:     Number(form.claim_amount),
        incident_date:    form.incident_date,
        location:         form.location.trim(),
        relief_sought:    form.relief_sought,
        evidence:         form.evidence.join(', '),
        category:         form.category,
      })
      setSaved(true)
      setIsDirty(false)
      setTimeout(() => onSave(updated), 800)
    } catch (err) {
      setSaveError(err.message || 'Failed to save. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <AnimatePresence>
      <motion.div
        className="ecm-overlay"
        initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
        onClick={(e) => { if (e.target === e.currentTarget) handleClose() }}
      >
        <motion.div
          className="ecm-panel"
          initial={{ opacity: 0, y: 40, scale: 0.97 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: 40, scale: 0.97 }}
          transition={{ type: 'spring', stiffness: 340, damping: 30 }}
        >
          {/* Header */}
          <div className="ecm-header">
            <div className="ecm-header-left">
              <div className="ecm-header-icon"><Edit3 size={16} /></div>
              <div>
                <h2 className="ecm-title">Edit Case Details</h2>
                <p className="ecm-subtitle">Changes will auto-regenerate your legal draft</p>
              </div>
            </div>
            <button className="ecm-close-btn" onClick={handleClose} aria-label="Close"><X size={18} /></button>
          </div>

          {/* Body */}
          <div className="ecm-body">
            {saved && (
              <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="ecm-success">
                <CheckCircle2 size={28} className="ecm-success-icon" />
                <div>
                  <p className="ecm-success-title">Changes saved!</p>
                  <p className="ecm-success-sub">Regenerating your legal draft…</p>
                </div>
              </motion.div>
            )}

            {saveError && (
              <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="ecm-error-banner">
                <AlertCircle size={14} />{saveError}
              </motion.div>
            )}

            {!saved && (
              <div className="ecm-grid">
                <Field icon={User} label="Your Full Name" error={errors.complainant_name}>
                  <input id="ecm-complainant" type="text" className={`ecm-input${errors.complainant_name?' ecm-input--error':''}`}
                    value={form.complainant_name} onChange={(e)=>set('complainant_name',e.target.value)}
                    placeholder="e.g., Ramesh Kumar" autoComplete="name" />
                </Field>

                <Field icon={Building2} label="Opposite Party / Company" error={errors.company_name}>
                  <input id="ecm-company" type="text" className={`ecm-input${errors.company_name?' ecm-input--error':''}`}
                    value={form.company_name} onChange={(e)=>set('company_name',e.target.value)}
                    placeholder="e.g., Samsung India Pvt. Ltd." />
                </Field>

                <Field icon={FileText} label="Incident Description" error={errors.description}>
                  <textarea id="ecm-description" className={`ecm-textarea${errors.description?' ecm-input--error':''}`}
                    value={form.description} onChange={(e)=>set('description',e.target.value)}
                    placeholder="Describe what happened in detail…" rows={4} />
                </Field>

                <Field icon={DollarSign} label="Claim Amount (₹)" error={errors.claim_amount}>
                  <div className="ecm-amount-wrap">
                    <span className="ecm-amount-prefix">₹</span>
                    <input id="ecm-amount" type="number" min="1" inputMode="numeric"
                      className={`ecm-input ecm-input--amount${errors.claim_amount?' ecm-input--error':''}`}
                      value={form.claim_amount} onChange={(e)=>set('claim_amount',e.target.value)}
                      placeholder="e.g., 25000" />
                  </div>
                </Field>

                <Field icon={Calendar} label="Date of Incident" error={errors.incident_date}>
                  <input id="ecm-date" type="date"
                    className={`ecm-input${errors.incident_date?' ecm-input--error':''}`}
                    value={form.incident_date} onChange={(e)=>set('incident_date',e.target.value)}
                    style={{colorScheme:'dark'}} />
                </Field>

                <Field icon={MapPin} label="Jurisdiction / Location" error={errors.location}>
                  <input id="ecm-location" type="text"
                    className={`ecm-input${errors.location?' ecm-input--error':''}`}
                    value={form.location} onChange={(e)=>set('location',e.target.value)}
                    placeholder="e.g., Maharashtra, Delhi" />
                </Field>

                <Field icon={Scale} label="Desired Relief" error={errors.relief_sought}>
                  <div className="ecm-choice-group">
                    {RELIEF_OPTIONS.map((opt) => (
                      <button key={opt} type="button"
                        className={`ecm-choice-btn${form.relief_sought===opt?' ecm-choice-btn--active':''}`}
                        onClick={()=>set('relief_sought',opt)}>
                        {form.relief_sought===opt && <CheckCircle2 size={12}/>}{opt}
                      </button>
                    ))}
                  </div>
                </Field>

                <Field icon={Tag} label="Case Category" error={errors.category}>
                  <select id="ecm-category" className="ecm-select"
                    value={form.category} onChange={(e)=>set('category',e.target.value)}>
                    {CASE_TYPES.map((ct)=>(<option key={ct.key} value={ct.key}>{ct.label}</option>))}
                  </select>
                </Field>

                <Field icon={Paperclip} label="Supporting Evidence" error={errors.evidence}>
                  <div className="ecm-checklist">
                    {EVIDENCE_OPTIONS.map((opt) => {
                      const on = form.evidence.includes(opt)
                      return (
                        <button key={opt} type="button" aria-pressed={on}
                          className={`ecm-check-btn${on?' ecm-check-btn--active':''}`}
                          onClick={()=>toggleEvidence(opt)}>
                          <span className={`ecm-check-box${on?' ecm-check-box--active':''}`}>
                            {on && <CheckCircle2 size={10} strokeWidth={3}/>}
                          </span>{opt}
                        </button>
                      )
                    })}
                  </div>
                </Field>
              </div>
            )}
          </div>

          {/* Footer */}
          {!saved && (
            <div className="ecm-footer">
              <button className="ecm-cancel-btn" onClick={handleClose} disabled={saving}>Cancel</button>
              <button className="ecm-save-btn" onClick={handleSave} disabled={saving} aria-busy={saving}>
                {saving
                  ? <><Loader2 size={15} className="animate-spin"/>Saving…</>
                  : <><Save size={15}/>Save Changes</>}
              </button>
            </div>
          )}
        </motion.div>
      </motion.div>
    </AnimatePresence>
  )
}
