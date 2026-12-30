import { Navigate, Route, Routes } from 'react-router-dom'
import AppShell from './components/layout/AppShell'
import AgentIntelligencePage from './pages/AgentIntelligence'
import AnalysisPage from './pages/Analysis'
import ContractReviewPage from './pages/ContractReview'
import DashboardPage from './pages/Dashboard'
import DeveloperDiagnosticsPage from './pages/DeveloperDiagnostics'
import HistoryPage from './pages/History'
import PlaybookPage from './pages/Playbook'

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<DashboardPage />} />
        <Route path="review" element={<ContractReviewPage />} />
        <Route path="analysis/:analysisId" element={<AnalysisPage />} />
        <Route path="agents" element={<AgentIntelligencePage />} />
        <Route path="playbook" element={<PlaybookPage />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="diagnostics" element={<DeveloperDiagnosticsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
