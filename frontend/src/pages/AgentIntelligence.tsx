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
        <section className="agent-grid">{analysis.agents.map((agent) => <AgentCard agent={agent} key={agent.agent} />)}</section>
        <section className="panel consensus-explainer"><div className="explainer-icon"><Sparkles size={18} /></div><div><strong>How consensus works</strong><p>D measures Groq/Gemini detection agreement. E checks whether cited passages support and align with the source clause. R applies deterministic playbook checks. Hugging Face similarity helps retrieve relevant clauses and does not cast a deviation vote.</p></div></section>
      </>}
    </div>
  )
}

function AgentCard({ agent }: { agent: AgentAssessment }) {
  const isSemantic = agent.agent === 'huggingface_semantic_matcher'
  const Icon = isSemantic ? ScanSearch : Sparkles
  return (
    <article className={`panel agent-card${agent.available ? '' : ' agent-unavailable'}`}>
      <div className="agent-card-heading"><div className={`agent-icon ${isSemantic ? 'semantic' : ''}`}><Icon size={18} /></div><div><div className="eyebrow">{agent.provider || 'Local agent'}</div><h3>{agent.agent.replaceAll('_', ' ')}</h3></div><span className={`status-badge ${agent.available ? 'success' : 'warning'}`}>{agent.available ? 'available' : 'unavailable'}</span></div>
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
    </article>
  )
}
