import { ArrowLeft, Check, CircleAlert, FileText, LoaderCircle, PencilLine, ShieldCheck, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../services/api'
import type { AnalysisResult, Finding } from '../types'

function scoreTone(score: number) {
  if (score >= 85) return 'tone-green'
  if (score >= 65) return 'tone-amber'
  return 'tone-red'
}

function FindingCard({ finding, analysisId, onReviewed }: { finding: Finding; analysisId: string; onReviewed: () => void }) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(finding.redline?.proposed_text ?? '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function decide(decision: 'approve' | 'reject' | 'edit') {
    setBusy(true)
    setError('')
    try {
      await api.review(analysisId, finding.id, decision, decision === 'edit' ? draft : undefined)
      setEditing(false)
      onReviewed()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not save review decision.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <article className="finding-card">
      <div className="finding-card-top">
        <div className="finding-title-group"><span className={`severity-pill ${finding.severity}`}>{finding.severity}</span><div><div className="rule-kicker">{finding.rule_id.replaceAll('_', ' ')}</div><h3>{finding.title}</h3></div></div>
        <div className={`confidence-chip ${scoreTone(finding.confidence.score)}`}><span>{finding.confidence.score.toFixed(0)}%</span><small>{finding.confidence.band.replaceAll('_', ' ')}</small></div>
      </div>

      <p className="finding-deviation">{finding.deviation}</p>
      <div className="finding-columns">
        <section className="evidence-block"><div className="mini-label"><FileText size={14} /> CONTRACT EVIDENCE</div>{finding.evidence.map((evidence, index) => <blockquote key={`${index}-${evidence.start_offset ?? 0}`}>{evidence.text}{evidence.section && <cite>{evidence.section}{evidence.page ? ` · page ${evidence.page}` : ''}</cite>}</blockquote>)}</section>
        <section className="redline-block"><div className="mini-label"><PencilLine size={14} /> PROPOSED REDLINE</div>{finding.redline ? <>
          <div className="redline-original"><span>REMOVE</span><p>{finding.redline.original_text}</p></div>
          {editing ? <textarea className="redline-editor" value={draft} onChange={(event) => setDraft(event.target.value)} aria-label="Edit proposed replacement language" /> : <div className="redline-proposed"><span>ADD</span><p>{finding.redline.proposed_text}</p></div>}
          <p className="redline-explanation">{finding.redline.explanation}</p>
        </> : <div className="unsupported-note"><CircleAlert size={16} /> The recommendation was withheld because its source text could not be validated.</div>}</section>
      </div>

      {finding.consensus && <div className="consensus-strip"><div><span className="mini-label">DETECTION</span><strong>{finding.consensus.detections}/{finding.consensus.expected_llm_agents}</strong></div><div><span className="mini-label">EVIDENCE</span><strong>{finding.consensus.evidence_agreement}%</strong></div><div><span className="mini-label">RULE CHECK</span><strong>{finding.consensus.rule_validation_status}</strong></div><div><span className="mini-label">HF MATCH</span><strong>{finding.consensus.semantic_match == null ? 'Unavailable' : `${finding.consensus.semantic_match.toFixed(0)}%`}</strong></div><span className={`status-badge ${finding.consensus.consensus_label === 'unanimous' ? 'success' : 'warning'}`}>{finding.consensus.consensus_label.replaceAll('_', ' ')}</span></div>}

      {finding.flags.length > 0 && <div className="flag-row">{finding.flags.map((flag) => <span className="flag-pill" key={flag}><CircleAlert size={12} /> {flag.replaceAll('_', ' ')}</span>)}</div>}
      {finding.confidence.reasons.length > 0 && <div className="confidence-reasons">{finding.confidence.reasons.map((reason) => <div key={reason}><CircleAlert size={14} /> {reason}</div>)}</div>}

      {error && <div className="inline-error">{error}</div>}
      <div className="review-actions">
        <span className={`review-state ${finding.review_status}`}>{finding.review_status.replaceAll('_', ' ')}</span>
        {editing ? <div className="button-row"><button className="button button-secondary button-small" disabled={busy} onClick={() => setEditing(false)}>Cancel</button><button className="button button-primary button-small" disabled={busy || !draft.trim()} onClick={() => decide('edit')}>{busy ? <LoaderCircle className="spin" size={14} /> : <Check size={14} />} Save edit</button></div> : <div className="button-row">
          {finding.redline && <button className="button button-secondary button-small" disabled={busy} onClick={() => setEditing(true)}><PencilLine size={14} /> Edit</button>}
          <button className="button button-danger-outline button-small" disabled={busy} onClick={() => decide('reject')}><X size={14} /> Reject</button>
          <button className="button button-primary button-small" disabled={busy} onClick={() => decide('approve')}><Check size={14} /> Approve</button>
        </div>}
      </div>
    </article>
  )
}

export default function AnalysisPage() {
  const { analysisId = '' } = useParams()
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    setLoading(true)
    api.analysis(analysisId).then(setAnalysis).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false))
  }, [analysisId])

  useEffect(load, [load])

  if (loading) return <div className="loading-state"><LoaderCircle className="spin" size={20} /> Loading analysis…</div>
  if (error || !analysis) return <div className="panel error-panel"><CircleAlert size={18} /><div><strong>Analysis unavailable</strong><p>{error || 'This analysis could not be found.'}</p><Link className="text-link" to="/history">Return to history</Link></div></div>

  return (
    <div className="page-stack">
      <Link className="back-link" to="/history"><ArrowLeft size={15} /> Review history</Link>
      <section className="analysis-hero panel"><div><div className="eyebrow">ANALYSIS WORKSPACE</div><h1>{analysis.contract_name}</h1><p className="page-lede">{analysis.findings.length} finding{analysis.findings.length === 1 ? '' : 's'} · {new Date(analysis.created_at).toLocaleString()}</p></div><div className="analysis-hero-score"><span className={`score-ring ${scoreTone(analysis.overall_confidence?.score ?? 0)}`}>{analysis.overall_confidence ? `${analysis.overall_confidence.score.toFixed(0)}%` : '—'}</span><span>Consensus score</span></div></section>
      {analysis.warnings.length > 0 && <section className="notice notice-warning">{analysis.warnings.map((warning) => <p key={warning}><CircleAlert size={15} /> {warning}</p>)}</section>}
      <section className="score-detail panel"><div><div className="eyebrow">CONFIDENCE MODEL</div><h2>Agreement, evidence, rule validation</h2></div><div className="score-bars">{[
        ['Detection agreement (D)', analysis.overall_confidence?.components.detection_agreement ?? 0],
        ['Evidence agreement (E)', analysis.overall_confidence?.components.evidence_agreement ?? 0],
        ['Rule validation (R)', analysis.overall_confidence?.components.rule_validation ?? 0],
      ].map(([label, score]) => <div className="score-bar-row" key={String(label)}><span>{label}</span><div className="score-bar-track"><i style={{ width: `${score}%` }} /></div><strong>{Number(score).toFixed(0)}</strong></div>)}</div></section>
      <div className="findings-heading"><div><div className="eyebrow">EVIDENCE & REDLINES</div><h2>Findings</h2></div><span className="human-review-note"><ShieldCheck size={15} /> Human approval required</span></div>
      {analysis.findings.length ? <div className="finding-list">{analysis.findings.map((finding) => <FindingCard key={finding.id} finding={finding} analysisId={analysis.id} onReviewed={load} />)}</div> : <div className="panel empty-compact"><ShieldCheck size={22} /><div><strong>No deviations returned</strong><p>Check agent availability and diagnostics before treating this as a clean review.</p></div></div>}
    </div>
  )
}
