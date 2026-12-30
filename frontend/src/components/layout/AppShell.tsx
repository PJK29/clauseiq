import { Activity, BookOpen, FileSearch, GitCompareArrows, History, LayoutDashboard, Plus, ShieldCheck } from 'lucide-react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'

const navigation = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/review', label: 'Contract Review', icon: FileSearch },
  { to: '/agents', label: 'Agent Intelligence', icon: GitCompareArrows },
  { to: '/playbook', label: 'Playbook', icon: BookOpen },
  { to: '/history', label: 'Review History', icon: History },
]

const titles: Record<string, string> = {
  '/': 'Overview',
  '/review': 'Contract Review',
  '/agents': 'Agent Intelligence',
  '/playbook': 'Playbook',
  '/history': 'Review History',
  '/diagnostics': 'Developer Diagnostics',
}

export default function AppShell() {
  const { pathname } = useLocation()
  const title = pathname.startsWith('/analysis/') ? 'Analysis Workspace' : titles[pathname] ?? 'ClauseIQ'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-lockup">
          <div className="brand-mark">C</div>
          <div>
            <div className="brand-name">ClauseIQ</div>
            <div className="brand-caption">CONTRACT INTELLIGENCE</div>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav className="primary-nav" aria-label="Main navigation">
          {navigation.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}>
              <Icon size={18} strokeWidth={1.8} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="local-status"><span className="status-dot" /> Local prototype</div>
          <NavLink className="diagnostics-link" to="/diagnostics"><Activity size={15} /> Developer diagnostics</NavLink>
          <div className="sidebar-footnote">Understand every clause.<br />Detect every deviation.</div>
        </div>
      </aside>

      <div className="main-frame">
        <header className="topbar">
          <div className="breadcrumb"><span>ClauseIQ</span><span className="breadcrumb-sep">/</span><strong>{title}</strong></div>
          <div className="topbar-actions">
            <span className="prototype-pill"><span /> PROTOTYPE</span>
            <NavLink className="button button-primary button-small" to="/review"><Plus size={16} /> New review</NavLink>
          </div>
        </header>
        <main className="page-content"><Outlet /></main>
        <footer className="app-footer"><span><ShieldCheck size={16} /> Human review required for every recommendation</span><NavLink className="footer-link" to="/diagnostics">Developer diagnostics</NavLink></footer>
      </div>
    </div>
  )
}
