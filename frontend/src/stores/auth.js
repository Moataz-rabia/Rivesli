# =============================================================================
# Fichier: auth.js
# Projet: Rivesli - Application de révision en français
# Description: Store Pinia pour la gestion de l'authentification et du statut utilisateur.
# =============================================================================
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { authApi } from '@/api/auth'

const TOKEN_KEY = 'rivesli_token'
const BANNER_KEY = 'rivesli_save_banner_dismissed'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const user = ref(null)
  const loading = ref(false)
  const error = ref('')
  const mergeReport = ref(null)
  const bannerDismissed = ref(localStorage.getItem(BANNER_KEY) === '1')
  let pending = null

  const isGuest = computed(() => user.value?.is_guest ?? true)
  const email = computed(() => user.value?.email || '')
  const showSaveBanner = computed(() => isGuest.value && !bannerDismissed.value)

  function setToken(value) {
    token.value = value
    if (value) localStorage.setItem(TOKEN_KEY, value)
    else localStorage.removeItem(TOKEN_KEY)
  }

  function applySession(data) {
    setToken(data.token)
    user.value = data.user
    error.value = ''
  }

  function clear() {
    setToken('')
    user.value = null
    mergeReport.value = null
  }

  async function ensureGuest() {
    if (pending) return pending
    pending = (async () => {
      if (!token.value) {
        const data = await authApi.guest()
        applySession(data)
        return token.value
      }
      if (!user.value) {
        try {
          user.value = await authApi.me(token.value)
        } catch (err) {
          if (err.status !== 401) throw err
          clear()
          const data = await authApi.guest()
          applySession(data)
        }
      }
      return token.value
    })().finally(() => {
      pending = null
    })
    return pending
  }

  async function register(values) {
    loading.value = true
    error.value = ''
    mergeReport.value = null
    try {
      const guestToken = await ensureGuest()
      const data = await authApi.register(
        { email: values.email, password: values.password, guest_token: guestToken },
        guestToken,
      )
      applySession(data)
      return data.user
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function login(values) {
    loading.value = true
    error.value = ''
    mergeReport.value = null
    try {
      const guestToken = await ensureGuest()
      const data = await authApi.login(
        { email: values.email, password: values.password, guest_token: guestToken },
        guestToken,
      )
      applySession(data)
      mergeReport.value = data.merged || null
      return data
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function logout() {
    clear()
    error.value = ''
    await ensureGuest()
  }

  async function deleteAccount() {
    loading.value = true
    error.value = ''
    try {
      const currentToken = await ensureGuest()
      await authApi.deleteMe(currentToken)
      clear()
      await ensureGuest()
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  function dismissSaveBanner() {
    localStorage.setItem(BANNER_KEY, '1')
    bannerDismissed.value = true
  }

  return {
    token,
    user,
    loading,
    error,
    mergeReport,
    bannerDismissed,
    isGuest,
    email,
    showSaveBanner,
    ensureGuest,
    register,
    login,
    logout,
    deleteAccount,
    dismissSaveBanner,
  }
})
