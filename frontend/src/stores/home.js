import { defineStore } from 'pinia'
import { ref } from 'vue'
import { home } from '@/api/home'

export const useHomeStore = defineStore('home', () => {
  const data = ref(null)
  const error = ref('')
  const loading = ref(false)

  async function load() {
    loading.value = true
    error.value = ''
    try {
      data.value = await home.get()
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  }

  return { data, error, loading, load }
})
