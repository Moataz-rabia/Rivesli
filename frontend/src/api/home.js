import { api } from './client'

export const home = {
  get: () => api('/home'),
}
