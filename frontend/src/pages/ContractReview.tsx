import { ArrowRight, FileText, LoaderCircle, ShieldCheck, UploadCloud } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../services/api'
import type { ContractRecord } from '../types'

export default function ContractReviewPage() {
  const [contracts, setContracts] = useState<ContractRecord[]>([])
  const [selectedId, setSelectedId] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const fileInput = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()

  useEffect(() => {
    api.contracts().then((response) => {
      setContracts(response.items)
      const sample = response.items.find((item) => item.is_sample)
      if (sample) setSelectedId(sample.id)
    }).catch((reason: Error) => setError(reason.message))
  }, [])

  async function uploadSelectedFile() {
    if (!file) return
    setBusy(true)
    setError('')
    setMessage('Uploading contract…')
    try {
      const uploaded = await api.uploadContract(file)
      setContracts((current) => [uploaded, ...current])
      setSelectedId(uploaded.id)
      setFile(null)
      if (fileInput.current) fileInput.current.value = ''
      setMessage(`${uploaded.filename} is ready for review.`)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Upload failed.')
      setMessage('')
    } finally {
      setBusy(false)
    }
  }

  async function runReview() {
    if (!selectedId) return
    setBusy(true)
    setError('')
    setMessage('Extracting clauses and comparing independent reviews…')
    try {
      const result = await api.analyze(selectedId)
      navigate(`/analysis/${result.id}`)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Analysis failed.')
      setMessage('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page-stack narrow-stack">
      <section className="page-heading compact-heading"><div><div className="eyebrow">NEW ANALYSIS</div><h1>Review a contract</h1><p className="page-lede">Choose the Northwind sample or upload a contract to compare against the Zycus standard playbook.</p></div></section>

      <section className="review-step-card">
        <div className="step-heading"><div className="step-token">01</div><div><h2>Select a contract</h2><p>DOCX, PDF, TXT, or Markdown · up to 20 MB</p></div></div>
        <label className="field-label" htmlFor="contract-choice">Available contracts</label>
        <select id="contract-choice" className="form-select" value={selectedId} onChange={(event) => setSelectedId(event.target.value)}>
          <option value="">Choose a contract…</option>
          {contracts.map((contract) => <option value={contract.id} key={contract.id}>{contract.filename}{contract.is_sample ? ' · supplied sample' : ''}</option>)}
        </select>
        {selectedId && <div className="selected-contract"><FileText size={18} /><div><strong>{contracts.find((item) => item.id === selectedId)?.filename}</strong><span>Ready for extraction and playbook comparison</span></div><ShieldCheck className="selected-check" size={18} /></div>}

        <div className="upload-divider"><span>or upload a new contract</span></div>
        <div className="upload-row">
          <input ref={fileInput} className="file-input" type="file" accept=".docx,.pdf,.txt,.md" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
          <button className="button button-secondary" type="button" onClick={() => fileInput.current?.click()}><UploadCloud size={17} /> Choose file</button>
          {file && <span className="file-name">{file.name}</span>}
          <button className="button button-quiet" type="button" disabled={!file || busy} onClick={uploadSelectedFile}>Upload</button>
        </div>
      </section>

      <section className="review-step-card">
        <div className="step-heading"><div className="step-token">02</div><div><h2>Playbook</h2><p>Seven contract rules · Zycus Standard</p></div></div>
        <div className="playbook-summary"><div className="playbook-summary-icon"><ShieldCheck size={20} /></div><div><strong>Zycus Standard Contract Playbook</strong><span>Liability · termination · renewal · data · indemnification · payment · jurisdiction</span></div><span className="rule-count">7 RULES</span></div>
      </section>

      {(message || error) && <div className={error ? 'notice notice-error' : 'notice notice-info'}>{error || message}</div>}
      <div className="review-submit-row"><span className="review-note">Every recommendation will need human approval.</span><button className="button button-primary" disabled={!selectedId || busy} onClick={runReview}>{busy ? <LoaderCircle className="spin" size={17} /> : null}{busy ? 'Working…' : 'Run analysis'}{!busy && <ArrowRight size={16} />}</button></div>
    </div>
  )
}
