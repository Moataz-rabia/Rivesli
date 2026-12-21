# =============================================================================
# Fichier: errors.js
# Projet: Rivesli - Application de révision en français
# Description: Classe d'erreur personnalisée pour les réponses du backend API.
# =============================================================================
export class ApiError extends Error {
  constructor(message, { status = 0, code = '', detail = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.detail = detail
  }
}

function detailMessage(detail, fallback) {
  if (typeof detail === 'string') return detail
  if (detail && typeof detail === 'object') return detail.message || detail.detail || fallback
  return fallback
}

export async function readApiError(response, fallback = 'Requête impossible.') {
  let payload = null
  try {
    payload = await response.json()
  } catch {}
  const code = typeof payload?.code === 'string' ? payload.code : ''
  return new ApiError(detailMessage(payload?.detail, fallback), {
    status: response.status,
    code,
    detail: payload?.detail ?? null,
  })
}
