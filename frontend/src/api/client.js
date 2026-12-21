# =============================================================================
# Fichier: client.js
# Projet: Rivesli - Application de révision en français
# Description: Wrapper fetch pour les appels API vers le backend FastAPI.
# =============================================================================
import { useAuthStore } from '@/stores/auth'
import { readApiError } from './errors'

export async function api(path, { method = 'GET', body, blob = false } = {}) {
  const auth = useAuthStore()
  await auth.ensureGuest()

  const headers = {}
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`

  let payload
  if (body !== undefined) {
    if (body instanceof FormData) {
      payload = body
    } else {
      headers['Content-Type'] = 'application/json'
      payload = JSON.stringify(body)
    }
  }

  const response = await fetch(`/api${path}`, { method, headers, body: payload })

  if (!response.ok) throw await readApiError(response, 'Requête impossible.')
  if (response.status === 204) return null
  if (blob) return response.blob()
  return response.json()
}
