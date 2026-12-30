import { ArrowLeft, Check, CircleAlert, FileText, LoaderCircle, PencilLine, ShieldCheck, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../services/api'
import type { AnalysisResult, Finding } from '../types'

type DiffPart = { text: string; kind: 'same' | 'removed' | 'added' }

function wordDiff(before: string, after: string): DiffPart[] {
  const oldWords = before.match(/\S+\s*/g) ?? []
  const newWords = after.match(/\S+\s*/g) ?? []
  const rows = oldWords.length + 1
  const cols = newWords.length + 1
  const lcs = Array.from({ length: rows }, () => Array<number>(cols).fill(0))
  for (let i = oldWords.length - 1; i >= 0; i--) {
    for (let j = newWords.length - 1; j >= 0; j--) {
      lcs[i][j] = oldWords[i].trim() === newWords[j].trim()
        ? lcs[i + 1][j + 1] + 1
        : Math.max(lcs[i + 1][j], lcs[i][j + 1])
    }
  }
  const parts: DiffPart[] = []
  const push = (text: string, kind: DiffPart['kind']) => {
    const last = parts[parts.length - 1]
    if (last?.kind === kind) last.text += text
    else parts.push({ text, kind })
  }
  let i = 0
  let j = 0
  while (i < oldWords.length || j < newWords.length) {
    if (i < oldWords.length && j < newWords.length && oldWords[i].trim() === newWords[j].trim()) {
      push(oldWords[i], 'same'); i++; j++
    } else if (i < oldWords.length && (j >= newWords.length || lcs[i + 1][j] >= lcs[i][j + 1])) {
      push(oldWords[i], 'removed'); i++
    } else {
      push(newWords[j], 'added'); j++
    }
  }
  return parts
}

function friendlyFlag(flag: string) {
  const labels: Record<string, string> = {
    agent_disagreement: 'Models differ on this finding',
    evidence_disagreement: 'Cited passages differ',
    redline_disagreement: 'Replacement wording differs',
    limited_provider_consensus: 'One model was available',
    rule_validation_uncertain: 'Playbook check is inconclusive',
    rule_validation_disagrees: 'Model and playbook check differ',
    unsupported_redline: 'Replacement wording was withheld',
  }
  return labels[flag]
}

function FindingDetail({ finding, analysisId, onReviewed }: { finding: Finding; analysisId: string; onReviewed: () => void }) {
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

  const diff = finding.redline ? wordDiff(finding.redline.original_text, editing ? draft : finding.redline.proposed_text) : []
  const visibleFlags = finding.flags.map(friendlyFlag).filter((value): value is string => Boolean(value))

  return <section className="finding-detail panel">
    <div className="finding-detail-heading">
      <div><div className="eyebrow">{finding.rule_id.replaceAll('_', ' ')}</div><h2>{finding.title}</h2></div>
      <span className={`severity-pill ${finding.severity}`}>{finding.severity} risk</span>
    </div>
    <p className="finding-deviation">{finding.deviation}</p>
    <section className="evidence-block"><div className="mini-label"><FileText size={16} /> CONTRACT EVIDENCE</div>{finding.evidence.map((evidence, index) => <blockquote key={`${index}-${evidence.start_offset ?? 0}`}>{evidence.text}{evidence.section && <cite>{evidence.section}{evidence.page ? ` · page ${evidence.page}` : ''}</cite>}</blockquote>)}</section>
    <section className="redline-block word-diff-block"><div className="mini-label"><PencilLine size={16} /> WORD-LEVEL PROPOSED CHANGE</div>{finding.redline ? <>
      {editing ? <textarea className="redline-editor" value={draft} onChange={(event) => setDraft(event.target.value)} aria-label="Edit proposed replacement language" /> : <p className="word-diff" aria-label="Removed words are struck through; added words are underlined">{diff.map((part, index) => <span className={`diff-${part.kind}`} key={`${part.kind}-${index}`}>{part.text}</span>)}</p>}
      <p className="redline-explanation">{finding.redline.explanation}</p>
    </> : <div className="unsupported-note"><CircleAlert size={17} /> The recommendation was withheld because its source text could not be validated.</div>}</section>
    {visibleFlags.length > 0 && <div className="review-guidance">{visibleFlags.map((label) => <span key={label}><CircleAlert size={15} /> {label}</span>)}</div>}
    {error && <div className="inline-error">{error}</div>}
    <div className="review-actions"><span className={`review-state ${finding.review_status}`}>{finding.review_status === 'required' ? 'Needs your review' : finding.review_status}</span>
      {editing ? <div className="button-row"><button className="button button-secondary" disabled={busy} onClick={() => setEditing(false)}>Cancel</button><button className="button button-primary" disabled={busy || !draft.trim()} onClick={() => decide('edit')}>{busy ? <LoaderCircle className="spin" size={16} /> : <Check size={16} />} Save edit</button></div> : <div className="button-row">
        {finding.redline && <button className="button button-secondary" disabled={busy} onClick={() => setEditing(true)}><PencilLine size={16} /> Edit</button>}
        <button className="button button-danger-outline" disabled={busy} onClick={() => decide('reject')}><X size={16} /> Reject</button>
        <button className="button button-primary" disabled={busy} onClick={() => decide('approve')}><Check size={16} /> Approve</button>
      </div>}
    </div>
  </section>
}

export default function AnalysisPage() {
  const { analysisId = '' } = useParams()
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(() => {
    setLoading(true)
    api.analysis(analysisId).then(setAnalysis).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false))
  }, [analysisId])

  useEffect(load, [load])

  if (loading) return <div className="loading-state"><LoaderCircle className="spin" size={20} /> Loading analysis...</div>
  if (error || !analysis) return <div className="panel error-panel"><CircleAlert size={18} /><div><strong>Analysis unavailable</strong><p>{error || 'This analysis could not be found.'}</p><Link className="text-link" to="/history">Return to history</Link></div></div>

  const selected = analysis.findings.find((finding) => finding.id === selectedId) ?? analysis.findings[0]
  return <div className="page-stack">
    <Link className="back-link" to="/history"><ArrowLeft size={16} /> Review history</Link>
    <section className="analysis-hero panel"><div><div className="eyebrow">ANALYSIS WORKSPACE</div><h1>{analysis.contract_name}</h1><p className="page-lede">{analysis.findings.length} finding{analysis.findings.length === 1 ? '' : 's'} · {new Date(analysis.created_at).toLocaleString()}</p></div>
      <div className="analysis-hero-score"><span className={`score-ring ${analysis.status === 'needs_review' ? 'tone-amber' : 'tone-green'}`}>{analysis.findings.length}</span><span>Findings</span></div></section>
    {analysis.warnings.length > 0 && <section className="notice notice-warning">{analysis.warnings.map((warning) => <p key={warning}><CircleAlert size={16} /> {warning}</p>)}</section>}
    <div className="findings-heading"><div><div className="eyebrow">EVIDENCE & REDLINES</div><h2>Review findings</h2></div><span className="human-review-note"><ShieldCheck size={16} /> Human approval required</span></div>
    {analysis.findings.length ? <div className="review-workspace">
      <nav className="finding-picker panel" aria-label="Analysis findings">{analysis.findings.map((finding, index) => <button className={`finding-picker-item${(selected?.id ?? '') === finding.id ? ' selected' : ''}`} key={finding.id} onClick={() => setSelectedId(finding.id)}>
        <span className={`severity-dot ${finding.severity}`} /><span className="finding-picker-copy"><strong>{finding.title}</strong><small>{finding.rule_id.replaceAll('_', ' ')}</small></span><span className="finding-number">{String(index + 1).padStart(2, '0')}</span>
      </button>)}</nav>
      {selected && <FindingDetail key={selected.id} finding={selected} analysisId={analysis.id} onReviewed={load} />}
    </div> : <div className="panel empty-compact"><ShieldCheck size={22} /><div><strong>No deviations returned</strong><p>Check provider availability and the playbook check before treating this as a clean review.</p></div></div>}
    <details className="score-detail panel"><summary><span><span className="eyebrow">HEURISTIC SCORE · NOT A LEGAL PROBABILITY</span><strong>Agreement, evidence, and rule validation</strong></span><span className="score-summary-value">{analysis.overall_confidence ? `${analysis.overall_confidence.score.toFixed(0)} heuristic score` : 'No score'}</span></summary>
      <p className="score-disclaimer">This score summarizes system signals. It is not the probability that a legal conclusion is correct.</p><div className="score-bars">{[
        ['Detection agreement (D)', analysis.overall_confidence?.components.detection_agreement ?? 0],
        ['Evidence agreement (E)', analysis.overall_confidence?.components.evidence_agreement ?? 0],
        ['Rule validation (R)', analysis.overall_confidence?.components.rule_validation ?? 0],
      ].map(([label, score]) => <div className="score-bar-row" key={String(label)}><span>{label}</span><div className="score-bar-track"><i style={{ width: `${score}%` }} /></div><strong>{Number(score).toFixed(0)}</strong></div>)}</div>
    </details>
  </div>
}
