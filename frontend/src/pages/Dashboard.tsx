import { ArrowRight, FileCheck2, FileClock, FileWarning, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import type { AnalysisResult } from '../types'

function shortDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value))
}

export default function DashboardPage() {
  const [items, setItems] = useState<AnalysisResult[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api.analyses().then((response) => setItems(response.items)).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false))
  }, [])

  const findings = items.flatMap((item) => item.findings)
  const needsReview = findings.filter((finding) => !['approved', 'rejected', 'edited'].includes(finding.review_status)).length
  const highRisk = findings.filter((finding) => ['high', 'critical'].includes(finding.severity)).length

  return (
    <div className="page-stack">
      <section className="page-heading-row">
        <div><div className="eyebrow">CONTRACT OPERATIONS</div><h1>Review with evidence.<br /><span>Negotiate with confidence.</span></h1><p className="page-lede">ClauseIQ compares vendor language against the Zycus playbook and brings disagreement into view.</p></div>
        <Link className="button button-primary" to="/review"><Sparkles size={17} /> Start a contract review <ArrowRight size={16} /></Link>
      </section>

      <section className="metric-grid" aria-label="Review metrics">
        <article className="metric-card"><div className="metric-label">Analyses run</div><div className="metric-value">{loading ? '—' : items.length}</div><div className="metric-foot">Saved contract reviews</div><div className="metric-icon blue"><FileClock size={18} /></div></article>
        <article className="metric-card"><div className="metric-label">Findings to review</div><div className="metric-value">{loading ? '—' : needsReview}</div><div className="metric-foot">Awaiting a human decision</div><div className="metric-icon amber"><FileWarning size={18} /></div></article>
        <article className="metric-card"><div className="metric-label">High or critical risk</div><div className="metric-value">{loading ? '—' : highRisk}</div><div className="metric-foot">Across saved analyses</div><div className="metric-icon red"><FileCheck2 size={18} /></div></article>
      </section>

      <section className="overview-grid">
        <div className="panel recent-panel">
          <div className="panel-heading"><div><div className="eyebrow">WORK QUEUE</div><h2>Recent analyses</h2></div><Link className="text-link" to="/history">View history <ArrowRight size={15} /></Link></div>
          {error ? <div className="inline-error">Backend unavailable: {error}</div> : loading ? <div className="skeleton-list"><i /><i /><i /></div> : items.length ? (
            <div className="analysis-list">{items.slice(0, 5).map((item) => <Link className="analysis-row" to={`/analysis/${item.id}`} key={item.id}>
              <div className="file-type-icon"><FileCheck2 size={18} /></div><div className="analysis-row-main"><strong>{item.contract_name}</strong><span>{shortDate(item.created_at)} · {item.findings.length} findings</span></div>
              <span className={`status-badge ${item.status === 'needs_review' ? 'warning' : 'neutral'}`}>{item.status.replaceAll('_', ' ')}</span><ArrowRight size={16} className="row-arrow" />
            </Link>)}</div>
          ) : <div className="empty-state"><div className="empty-icon"><FileSearchIcon /></div><h3>No analyses yet</h3><p>Start with the Northwind sample or upload a vendor contract. Results and evidence will appear here.</p><Link className="button button-secondary" to="/review">Start first review <ArrowRight size={15} /></Link></div>}
        </div>

        <aside className="panel pipeline-panel">
          <div className="eyebrow">HOW CLAUSEIQ REVIEWS</div><h2>Independent views.<br />Visible uncertainty.</h2><p className="subtle-copy">Two model reviews are compared against local semantic matching and deterministic playbook checks.</p>
          <div className="pipeline-steps">
            <div className="pipeline-step"><span className="step-number">01</span><div><strong>Extract clauses</strong><small>Keep exact contract evidence</small></div></div>
            <div className="pipeline-step"><span className="step-number">02</span><div><strong>Compare perspectives</strong><small>Gemini · Groq · semantic match</small></div></div>
            <div className="pipeline-step"><span className="step-number">03</span><div><strong>Validate & review</strong><small>Rule checks with human approval</small></div></div>
          </div>
          <Link className="text-link" to="/agents">Explore agent outputs <ArrowRight size={15} /></Link>
        </aside>
      </section>
    </div>
  )
}

function FileSearchIcon() {
  return <FileClock size={21} />
}
