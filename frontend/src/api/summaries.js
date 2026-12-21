import { api } from './client'

export const summaries = {
  list: () => api('/summaries'),
  get: (id) => api(`/summaries/${id}`),
  upload(file) {
    const form = new FormData()
    form.append('file', file)
    return api('/summaries', { method: 'POST', body: form })
  },
  open: (id) => api(`/summaries/${id}/open`, { method: 'POST' }),
  exportPdf: (id) => api(`/summaries/${id}/export.pdf`, { blob: true }),
  remove: (id) => api(`/summaries/${id}`, { method: 'DELETE' }),
}
