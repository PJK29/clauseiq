import { ArrowRight, CircleAlert, LoaderCircle, ScanSearch, Sparkles, Waypoints } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import type { AgentAssessment, AnalysisResult } from '../types'

function latestFirst(items: AnalysisResult[]) {
  return [...items].sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
}

export default function AgentIntelligencePage() {
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api.analyses().then(({ items }) => setAnalysis(latestFirst(items)[0] ?? null)).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="loading-state"><LoaderCircle className="spin" size={19} /> Loading agent results…</div>
  if (error) return <div className="notice notice-error">{error}</div>

  return (
    <div className="page-stack">
      <section className="page-heading compact-heading"><div><div className="eyebrow">INDEPENDENT PERSPECTIVES</div><h1>Agent intelligence</h1><p className="page-lede">Compare model findings, cited evidence, severity, and proposed language. Semantic similarity is displayed separately from model votes.</p></div></section>
      {!analysis ? <div className="panel empty-state"><div className="empty-icon"><Waypoints size={22} /></div><h3>No agent runs yet</h3><p>Run a contract review to see Gemini and Groq findings next to the local Hugging Face semantic matcher.</p><Link className="button button-primary" to="/review">Start a review <ArrowRight size={15} /></Link></div> : <>
        <section className="panel agent-summary"><div><div className="eyebrow">LATEST ANALYSIS</div><h2>{analysis.contract_name}</h2><p>{analysis.findings.length} consensus finding{analysis.findings.length === 1 ? '' : 's'} · {new Date(analysis.created_at).toLocaleString()}</p></div><Link className="text-link" to={`/analysis/${analysis.id}`}>Open workspace <ArrowRight size={15} /></Link></section>
        <ComparisonPanel analysis={analysis} />
        <section className="agent-grid">{analysis.agents.map((agent) => <AgentCard agent={agent} key={agent.agent} />)}</section>
        <section className="panel consensus-explainer"><div className="explainer-icon"><Sparkles size={18} /></div><div><strong>How consensus works</strong><p>D measures Groq/Gemini detection agreement. E checks whether cited passages support and align with the source clause. R applies deterministic playbook checks. Hugging Face similarity helps retrieve relevant clauses and does not cast a deviation vote.</p><p className="score-disclaimer">The displayed consensus score is a heuristic summary of these signals, not a probability that a legal conclusion is correct.</p></div></section>
      </>}
    </div>
  )
}

function ComparisonPanel({ analysis }: { analysis: AnalysisResult }) {
  const gemini = analysis.agents.find((agent) => agent.agent === 'gemini_analyst')
  const groq = analysis.agents.find((agent) => agent.agent === 'groq_analyst')
  const pairKey = (finding: { clause_id: string; rule_id: string }) => `${finding.clause_id}|${finding.rule_id}`
  const geminiFindings = new Map((gemini?.findings ?? []).map((finding) => [pairKey(finding), finding]))
  const groqFindings = new Map((groq?.findings ?? []).map((finding) => [pairKey(finding), finding]))
  const pairs = new Set([...geminiFindings.keys(), ...groqFindings.keys()])
  const normalize = (value?: string | null) => (value ?? '').replace(/\s+/g, ' ').trim().toLowerCase()

  return <section className="panel comparison-panel">
    <div className="panel-heading"><div><div className="eyebrow">PROVIDER-TO-PROVIDER</div><h2>Finding comparison</h2></div><span className="comparison-key">Same clause and rule are grouped together</span></div>
    {!pairs.size ? <div className="agent-no-findings">No provider findings are available for comparison.</div> : <div className="comparison-list">{[...pairs].map((key) => {
      const left = geminiFindings.get(key)
      const right = groqFindings.get(key)
      const sample = left ?? right!
      const leftEvidence = normalize(left?.evidence)
      const rightEvidence = normalize(right?.evidence)
      const sameEvidence = Boolean(leftEvidence && rightEvidence && (leftEvidence === rightEvidence || leftEvidence.includes(rightEvidence) || rightEvidence.includes(leftEvidence)))
      const sameRedline = Boolean(left?.suggested_redline && right?.suggested_redline && normalize(left.suggested_redline) === normalize(right.suggested_redline))
      const sameSeverity = Boolean(left?.risk_level && right?.risk_level && left.risk_level === right.risk_level)
      const result = analysis.findings.find((finding) => finding.rule_id === sample.rule_id)
      const missingLabel = (agent: AgentAssessment | undefined) => agent?.available ? 'No finding returned' : 'Provider unavailable'
      return <details className="comparison-row" key={key}>
        <summary className="comparison-row-head"><strong>{sample.rule_id.replaceAll('_', ' ')}</strong><span className="comparison-clause">{sample.original_text || 'Clause evidence not returned'}</span><span className={`status-badge ${result?.consensus?.consensus_label === 'unanimous' ? 'success' : 'warning'}`}>{result?.consensus?.consensus_label.replaceAll('_', ' ') ?? 'No consensus finding'}</span></summary>
        <div className="comparison-agents">
          <ProviderFinding name="Gemini" finding={left} unavailable={missingLabel(gemini)} />
          <ProviderFinding name="Groq" finding={right} unavailable={missingLabel(groq)} />
        </div>
        <div className="comparison-signals"><span className={left && right ? 'signal-good' : 'signal-muted'}>{left && right ? 'Both detected' : left || right ? 'Detection differs' : 'No detection'}</span><span className={sameEvidence ? 'signal-good' : 'signal-muted'}>{sameEvidence ? 'Evidence matches' : 'Evidence differs or unavailable'}</span><span className={sameSeverity ? 'signal-good' : 'signal-muted'}>{sameSeverity ? 'Severity matches' : 'Severity differs or unavailable'}</span><span className={sameRedline ? 'signal-good' : 'signal-muted'}>{sameRedline ? 'Redlines match' : 'Redlines differ or unavailable'}</span><span>System action: {result ? (result.flags.length ? 'flagged for human review' : 'presented for review') : 'no merged finding'}</span></div>
      </details>
    })}</div>}
  </section>
}

function ProviderFinding({ name, finding, unavailable }: { name: string; finding?: AgentAssessment['findings'][number]; unavailable: string }) {
  return <div className="provider-finding"><div className="provider-finding-title"><strong>{name}</strong><span className={`status-badge ${finding ? 'warning' : 'neutral'}`}>{finding ? (finding.deviation_detected ? 'deviation' : 'no deviation') : unavailable}</span></div>
    {finding && <><p><b>Evidence</b> {finding.evidence || 'Not returned'}</p><p><b>Reason</b> {finding.reason || 'Not returned'}</p><p><b>Severity</b> {finding.risk_level || 'Not returned'}</p><p><b>Redline</b> {finding.suggested_redline || 'Not returned'}</p></>}
  </div>
}

function AgentCard({ agent }: { agent: AgentAssessment }) {
  const isSemantic = agent.agent === 'huggingface_semantic_matcher'
  const Icon = isSemantic ? ScanSearch : Sparkles
  return (
    <details className={`panel agent-card${agent.available ? '' : ' agent-unavailable'}`}>
      <summary className="agent-card-heading"><div className={`agent-icon ${isSemantic ? 'semantic' : ''}`}><Icon size={18} /></div><div><div className="eyebrow">{agent.provider || 'Local agent'}</div><h3>{agent.agent.replaceAll('_', ' ')}</h3></div><span className={`status-badge ${agent.available ? 'success' : 'warning'}`}>{agent.available ? 'available' : 'unavailable'}</span></summary>
      {agent.model && <div className="agent-model">{agent.model}</div>}
      <p className="agent-summary-copy">{agent.summary}</p>
      {agent.confidence != null && <div className="agent-self-score"><span>Model self-assessment</span><strong>{agent.confidence.toFixed(0)}%</strong><small>Displayed for context; excluded from consensus score.</small></div>}
      {agent.findings.length > 0 ? <div className="agent-finding-list">{agent.findings.map((finding, index) => <div className="agent-finding" key={`${finding.clause_id}-${finding.rule_id}-${index}`}>
        <div className="agent-finding-top"><strong>{finding.rule_id.replaceAll('_', ' ')}</strong>{finding.deviation_detected == null ? <span className="status-badge semantic-badge">semantic match</span> : <span className={`status-badge ${finding.deviation_detected ? 'warning' : 'success'}`}>{finding.deviation_detected ? 'deviation detected' : 'no deviation'}</span>}</div>
        {finding.semantic_similarity != null && <div className="semantic-score"><span>Semantic relevance</span><strong>{finding.semantic_similarity.toFixed(0)}%</strong><div className="score-bar-track"><i style={{ width: `${finding.semantic_similarity}%` }} /></div></div>}
        {finding.evidence && <blockquote className="agent-evidence">{finding.evidence}</blockquote>}
        {finding.reason && <p>{finding.reason}</p>}
        {finding.suggested_redline && <div className="agent-redline"><span>Suggested replacement</span><p>{finding.suggested_redline}</p></div>}
      </div>)}</div> : <div className="agent-no-findings">{agent.available ? <><CircleAlert size={14} /> No findings returned by this agent.</> : 'Configure this provider to include its perspective.'}</div>}
      {agent.disagreement_notes.length > 0 && <div className="agent-disagreement">{agent.disagreement_notes.join(' · ')}</div>}
    </details>
  )
}
