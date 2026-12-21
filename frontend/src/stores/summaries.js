# =============================================================================
# Fichier: summaries.js
# Projet: Rivesli - Application de révision en français
# Description: Store Pinia pour la gestion des résumés (état, statut, méthodes).
# =============================================================================
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { summaries } from '@/api/summaries'
import { summaryErrorMessage } from '@/utils/summary'

const POLL_MS = 3000

export const useSummariesStore = defineStore('summaries', () => {
  const items = ref([])
  const current = ref(null)
  const error = ref('')
  const loading = ref(false)
  const uploading = ref(false)
  let pollTimer = null
  let polling = false

  function stopPolling() {
    if (pollTimer) clearInterval(pollTimer)
    pollTimer = null
    polling = false
  }

  function clearError() {
    error.value = ''
  }

  function syncSummary(updated) {
    if (!updated) return
    const index = items.value.findIndex((item) => item.id === updated.id)
    if (index === -1) items.value.unshift(updated)
    else items.value.splice(index, 1, updated)
    if (current.value?.id === updated.id) current.value = updated
  }

  function watchSummary(id) {
    stopPolling()
    pollTimer = setInterval(async () => {
      if (polling) return
      polling = true
      try {
        const updated = await summaries.get(id)
        syncSummary(updated)
        if (updated.status !== 'en_cours') stopPolling()
      } catch (err) {
        error.value = summaryErrorMessage(err)
        stopPolling()
      } finally {
        polling = false
      }
    }, POLL_MS)
  }

  async function fetchList() {
    loading.value = true
    clearError()
    try {
      items.value = await summaries.list()
    } catch (err) {
      error.value = summaryErrorMessage(err)
    } finally {
      loading.value = false
    }
  }

  async function fetchOne(id) {
    if (!id) return
    stopPolling()
    loading.value = true
    clearError()
    try {
      current.value = await summaries.get(id)
      syncSummary(current.value)
      if (current.value.status === 'pret') {
        try {
          await summaries.open(id)
        } catch {}
      }
      if (current.value.status === 'en_cours') watchSummary(id)
    } catch (err) {
      error.value = summaryErrorMessage(err)
    } finally {
      loading.value = false
    }
  }

  async function upload(file) {
    clearError()
    uploading.value = true
    try {
      const created = await summaries.upload(file)
      syncSummary(created)
      current.value = created
      return created
    } catch (err) {
      error.value = summaryErrorMessage(err)
      throw err
    } finally {
      uploading.value = false
    }
  }

  async function remove(id) {
    clearError()
    try {
      await summaries.remove(id)
      items.value = items.value.filter((item) => item.id !== id)
      if (current.value?.id === id) {
        stopPolling()
        current.value = null
      }
      return true
    } catch (err) {
      error.value = summaryErrorMessage(err)
      return false
    }
  }

  return {
    items,
    current,
    error,
    loading,
    uploading,
    fetchList,
    fetchOne,
    upload,
    remove,
    stopPolling,
  }
})
