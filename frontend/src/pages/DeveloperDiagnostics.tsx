import { Activity, CheckCircle2, CircleAlert, Database, LoaderCircle, RefreshCw, Server, Workflow } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '../services/api'
import type { Diagnostics } from '../types'

export default function DeveloperDiagnosticsPage() {
  const [details, setDetails] = useState<Diagnostics | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const load = useCallback(() => {
    setLoading(true)
    api.diagnostics().then(setDetails).catch((reason: Error) => setError(reason.message)).finally(() => setLoading(false))
  }, [])
  useEffect(load, [load])

  return (
    <div className="page-stack">
      <section className="page-heading-row compact-heading"><div><div className="eyebrow">SYSTEM STATUS</div><h1>Developer diagnostics</h1><p className="page-lede">Provider configuration and local persistence state. API keys are never returned here.</p></div><button className="button button-secondary" onClick={load} disabled={loading}><RefreshCw size={15} className={loading ? 'spin' : ''} /> Refresh</button></section>
      {loading && !details ? <div className="loading-state"><LoaderCircle className="spin" size={18} /> Checking backend…</div> : error ? <div className="notice notice-error"><CircleAlert size={16} /> Backend diagnostics unavailable: {error}</div> : details && <>
        <div className="diagnostics-grid">
          <StatusCard title="Backend API" label="Connected" available icon={<Server size={18} />} detail="FastAPI responded to the diagnostics request." />
          <StatusCard title="Google Gemini" label={details.gemini_configured ? 'Configured' : 'Missing key'} available={details.gemini_configured} icon={<Activity size={18} />} detail={details.gemini_model || 'Set Gemini_API_Key in backend/.env.'} />
          <StatusCard title="Groq" label={details.groq_configured ? 'Configured' : 'Missing key'} available={details.groq_configured} icon={<Workflow size={18} />} detail={details.groq_model || 'Set GROQ_API_KEY in backend/.env.'} />
          <StatusCard title="Hugging Face matcher" label="Local model" available icon={<Activity size={18} />} detail={details.huggingface_model} />
          <StatusCard title="Persistence" label="Ready" available icon={<Database size={18} />} detail={details.persistence} />
        </div>
        <div className="panel diagnostic-note"><strong>Provider output and logs</strong><p>Groq and Gemini outputs are saved with each analysis for comparison. The Hugging Face model reports semantic relevance only. Provider failures appear in the analysis warnings and server logs.</p></div>
      </>}
    </div>
  )
}

function StatusCard({ title, label, detail, icon, available }: { title: string; label: string; detail: string; icon: ReactNode; available: boolean }) {
  return <article className="panel diagnostic-card"><div className={`diagnostic-icon ${available ? 'ok' : 'missing'}`}>{icon}</div><div className="diagnostic-copy"><div className="diagnostic-title-row"><h2>{title}</h2><span className={`status-badge ${available ? 'success' : 'warning'}`}>{available ? <CheckCircle2 size={12} /> : <CircleAlert size={12} />}{label}</span></div><p>{detail}</p></div></article>
}
