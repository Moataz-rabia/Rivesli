# =============================================================================
# Fichier: tasks.js
# Projet: Rivesli - Application de révision en français
# Description: Store Pinia pour la gestion des tâches (liste, statut, filtres).
# =============================================================================
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/api/client'

export const useTasksStore = defineStore('tasks', () => {
  const items = ref([])
  const error = ref(null)

  async function fetchAll() {
    try {
      items.value = await api('/tasks')
      error.value = null
    } catch (e) {
      error.value = e.message
    }
  }

  async function add(title, extra = {}) {
    items.value.push(await api('/tasks', { method: 'POST', body: { title, ...extra } }))
  }

  async function toggle(task) {
    const updated = await api(`/tasks/${task.id}`, { method: 'PATCH', body: { done: !task.done } })
    Object.assign(task, updated)
  }

  async function remove(task) {
    await api(`/tasks/${task.id}`, { method: 'DELETE' })
    items.value = items.value.filter((t) => t.id !== task.id)
  }

  return { items, error, fetchAll, add, toggle, remove }
})
