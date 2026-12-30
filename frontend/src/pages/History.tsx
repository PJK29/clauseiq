import { ArrowDownToLine, ArrowRight, FileText, LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'
import type { AnalysisResult } from '../types'

export default function HistoryPage() {
  const [items, setItems] = useState<AnalysisResult[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { api.analyses().then((response) => setItems(response.items)).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false)) }, [])

  return (
    <div className="page-stack">
      <section className="page-heading-row compact-heading"><div><div className="eyebrow">SAVED WORK</div><h1>Review history</h1><p className="page-lede">Past analyses and reviewer decisions are stored locally for this prototype.</p></div><div className="button-row"><a className="button button-secondary" href={api.historyCsv}><ArrowDownToLine size={16} /> Analysis CSV</a><a className="button button-secondary" href={api.reviewsCsv}><ArrowDownToLine size={16} /> Decisions CSV</a></div></section>
      <section className="panel history-panel">
        <div className="table-heading"><span>Contract</span><span>Findings</span><span>Consensus</span><span>Status</span><span>Created</span><span /></div>
        {loading ? <div className="loading-state"><LoaderCircle className="spin" size={18} /> Loading history…</div> : error ? <div className="inline-error">{error}</div> : items.length ? <div>{items.map((item) => <Link className="history-row" to={`/analysis/${item.id}`} key={item.id}>
          <span className="history-contract"><i><FileText size={16} /></i><strong>{item.contract_name}</strong></span><span>{item.findings.length}</span><span>{item.overall_confidence ? `${item.overall_confidence.score.toFixed(0)}%` : '—'}</span><span><b className={`status-badge ${item.status === 'needs_review' ? 'warning' : 'neutral'}`}>{item.status.replaceAll('_', ' ')}</b></span><span>{new Date(item.created_at).toLocaleDateString()}</span><ArrowRight size={15} />
        </Link>)}</div> : <div className="empty-state"><div className="empty-icon"><FileText size={20} /></div><h3>Nothing saved yet</h3><p>Completed contract analyses will appear here.</p><Link className="button button-primary" to="/review">Start a review <ArrowRight size={15} /></Link></div>}
      </section>
    </div>
  )
}
