import { ArrowUpRight, BookOpenCheck, LoaderCircle } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../services/api'
import type { Playbook } from '../types'

export default function PlaybookPage() {
  const [playbook, setPlaybook] = useState<Playbook | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => { api.playbook().then(setPlaybook).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false)) }, [])

  if (loading) return <div className="loading-state"><LoaderCircle className="spin" size={19} /> Loading playbook…</div>
  if (error || !playbook) return <div className="notice notice-error">{error || 'Playbook unavailable.'}</div>

  return (
    <div className="page-stack">
      <section className="page-heading compact-heading"><div><div className="eyebrow">REVIEW STANDARD · VERSION {playbook.version}</div><h1>{playbook.name}</h1><p className="page-lede">{playbook.description} Review the standard and deterministic checks used for each analysis.</p></div></section>
      <section className="playbook-rule-grid">{playbook.rules.map((rule, index) => <article className="panel rule-card" key={rule.id}>
        <div className="rule-card-top"><span className="rule-index">{String(index + 1).padStart(2, '0')}</span><span className={`severity-pill ${rule.severity}`}>{rule.severity}</span></div>
        <h2>{rule.title}</h2><p className="rule-requirement">{rule.requirement}</p>
        <div className="rule-guidance"><div><BookOpenCheck size={14} /> EVALUATION GUIDANCE</div><p>{rule.evaluation_guidance}</p></div>
        <div className="rule-id">{rule.id}<ArrowUpRight size={13} /></div>
      </article>)}</section>
    </div>
  )
}
