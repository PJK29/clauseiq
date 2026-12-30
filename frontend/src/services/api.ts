import type {
  AnalysisListResponse,
  AnalysisResult,
  ContractListResponse,
  ContractRecord,
  Diagnostics,
  Playbook,
} from '../types'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '')
  .trim()
  .replace(/\/+$/, '')
  .replace(/\/api$/i, '')
  .replace(/\.$/, '')

function apiUrl(path: string): string {
  if (import.meta.env.PROD && !API_BASE_URL) {
    throw new Error('VITE_API_BASE_URL is missing from the frontend deployment environment. Redeploy after setting it to the backend origin.')
  }
  return `${API_BASE_URL}${path}`
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(apiUrl(url), init)
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json() as { detail?: string }
      if (body.detail) message = body.detail
    } catch {
      // Keep the status-based message when the response isn't JSON.
    }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export const api = {
  contracts: () => request<ContractListResponse>('/api/contracts'),
  analyses: () => request<AnalysisListResponse>('/api/analyses'),
  analysis: (id: string) => request<AnalysisResult>(`/api/analyses/${id}`),
  playbook: () => request<Playbook>('/api/playbook'),
  diagnostics: () => request<Diagnostics>('/api/diagnostics'),
  uploadContract: (file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<ContractRecord>('/api/contracts', { method: 'POST', body })
  },
  analyze: (contractId: string) => request<AnalysisResult>('/api/analyses', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ contract_id: contractId, playbook_id: 'zycus_standard' }),
  }),
  review: (analysisId: string, findingId: string, decision: 'approve' | 'reject' | 'edit', editedRedline?: string) =>
    request(`/api/analyses/${analysisId}/findings/${findingId}/review`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision, edited_redline: editedRedline }),
    }),
  historyCsv: apiUrl('/api/history.csv'),
  reviewsCsv: apiUrl('/api/reviews.csv'),
}
