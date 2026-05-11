import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowLeft, Download, Printer, CheckCircle2, FileText, Share2 } from 'lucide-react'
import { generateDocument } from '../services/api.js'
import Button from '../components/ui/Button.jsx'
import './DocumentPreview.css'

export default function DocumentPreview() {
  const { docType } = useParams()
  const navigate = useNavigate()
  const [document, setDocument] = useState(null)
  const [loading, setLoading] = useState(true)
  const [downloading, setDownloading] = useState(false)

  useEffect(() => {
    generateDocument('case_001', docType)
      .then(setDocument)
      .finally(() => setLoading(false))
  }, [docType])

  const handleDownload = () => {
    setDownloading(true)
    setTimeout(() => {
      setDownloading(false)
      // In a real app, trigger PDF download here
      alert('Document downloaded successfully! (Mock)')
    }, 1500)
  }

  const handlePrint = () => {
    window.print()
  }

  if (loading) {
    return (
      <div className="doc-preview container">
        <div className="doc-preview__loading">
          <div className="doc-preview__spinner"></div>
          <p>Generating your legal document...</p>
        </div>
      </div>
    )
  }

  if (!document) return null

  return (
    <div className="doc-preview container">
      {/* Header (hidden in print mode) */}
      <div className="doc-preview__header no-print">
        <div className="doc-preview__header-left">
          <button className="doc-preview__back" onClick={() => navigate(-1)}>
            <ArrowLeft size={20} /> Back
          </button>
          <div>
            <h1>{document.title}</h1>
            <div className="doc-preview__meta">
              <span className="doc-preview__status">
                <CheckCircle2 size={14} /> Generated Successfully
              </span>
              <span className="doc-preview__id">Doc ID: {document.id}</span>
            </div>
          </div>
        </div>

        <div className="doc-preview__actions">
          <Button variant="ghost" icon={Share2}>Share</Button>
          <Button variant="outline" icon={Printer} onClick={handlePrint}>Print</Button>
          <Button 
            variant="primary" 
            icon={Download} 
            loading={downloading}
            onClick={handleDownload}
          >
            Download PDF
          </Button>
        </div>
      </div>

      {/* Main Document Content */}
      <motion.div 
        className="doc-preview__paper"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="doc-preview__watermark">NyaayPath Draft</div>
        <pre className="doc-preview__content">
          {document.content}
        </pre>
      </motion.div>

      {/* Warning Banner */}
      <div className="doc-preview__warning no-print">
        <FileText size={16} />
        <p>
          <strong>Please review carefully.</strong> This document was generated based on your inputs. 
          You may need to sign it physically before submitting it to the Consumer Commission.
        </p>
      </div>
    </div>
  )
}
