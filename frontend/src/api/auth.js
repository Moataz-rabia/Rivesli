import { readApiError } from './errors'

async function request(path, { method = 'GET', body = null, token = '' } = {}) {
  const headers = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  const response = await fetch(`/api/auth${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  })

  if (!response.ok) throw await readApiError(response, 'Authentification impossible.')
  if (response.status === 204) return null
  return response.json()
}

export const authApi = {
  guest: () => request('/guest', { method: 'POST' }),
  register: (values, token) => request('/register', { method: 'POST', body: values, token }),
  login: (values, token) => request('/login', { method: 'POST', body: values, token }),
  me: (token) => request('/me', { token }),
  deleteMe: (token) => request('/me', { method: 'DELETE', token }),
}
