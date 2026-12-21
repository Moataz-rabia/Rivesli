# =============================================================================
# Fichier: tour.js
# Projet: Rivesli - Application de révision en français
# Description: Store Pinia pour l'état du guide de tournée (étapes complétées).
# =============================================================================
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { steps } from '@/tour/steps'

const STORAGE_KEY = 'tour-done-v1'

function readDone() {
  try {
    return localStorage.getItem(STORAGE_KEY) === '1'
  } catch {
    return false
  }
}

function writeDone() {
  try {
    localStorage.setItem(STORAGE_KEY, '1')
  } catch {}
}

export const useTourStore = defineStore('tour', () => {
  const done = ref(readDone())
  const active = ref(false)
  const index = ref(0)
  const replayRequested = ref(false)
  let startTimer = null

  function clearTimer() {
    if (startTimer) clearTimeout(startTimer)
    startTimer = null
  }

  function start({ force = false } = {}) {
    if (!force && done.value) return
    clearTimer()
    index.value = 0
    active.value = true
  }

  function schedule() {
    if (done.value || active.value || replayRequested.value) return
    clearTimer()
    startTimer = setTimeout(() => start(), 1200)
  }

  function next() {
    if (index.value >= steps.length - 1) finish()
    else index.value += 1
  }

  function finish() {
    clearTimer()
    active.value = false
    replayRequested.value = false
    done.value = true
    writeDone()
  }

  function cancel() {
    clearTimer()
    active.value = false
    replayRequested.value = false
  }

  function requestReplay() {
    clearTimer()
    replayRequested.value = true
  }

  function consumeReplay() {
    if (!replayRequested.value) return false
    replayRequested.value = false
    start({ force: true })
    return true
  }

  return {
    done,
    active,
    index,
    replayRequested,
    start,
    schedule,
    next,
    finish,
    cancel,
    requestReplay,
    consumeReplay,
  }
})
