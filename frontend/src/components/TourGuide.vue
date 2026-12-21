# =============================================================================
# Fichier: TourGuide.vue
# Projet: Rivesli - Application de révision en français
# Description: Guide de tournée guidant l'utilisateur dans la découverte de l'app.
# =============================================================================
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useTourStore } from '@/stores/tour'
import { steps } from '@/tour/steps'

const route = useRoute()
const tour = useTourStore()
const bubble = ref(null)
const nextButton = ref(null)
const safeArea = ref(null)
const holeStyle = ref({})
const bubbleStyle = ref({})
const arrowStyle = ref({})
const placement = ref('below')
const ready = ref(false)
let replayTimer = null

const step = computed(() => steps[tour.index] || null)
const isLast = computed(() => tour.index >= steps.length - 1)

async function measure() {
  if (!tour.active || !step.value || route.path !== '/') return false
  await nextTick()

  const target = document.querySelector(`[data-tour="${step.value.target}"]`)
  if (!target) {
    tour.next()
    return false
  }

  const rect = target.getBoundingClientRect()
  if (!rect.width || !rect.height) {
    tour.next()
    return false
  }

  const padding = 12
  holeStyle.value = {
    width: `${rect.width + padding * 2}px`,
    height: `${rect.height + padding * 2}px`,
    transform: `translate3d(${Math.round(rect.left - padding)}px, ${Math.round(rect.top - padding)}px, 0)`,
  }

  await nextTick()
  const bubbleEl = bubble.value
  if (!bubbleEl) return false

  const bubbleRect = bubbleEl.getBoundingClientRect()
  const safeInset = safeArea.value?.getBoundingClientRect().height || 0
  const viewportWidth = window.innerWidth
  const viewportHeight = window.innerHeight
  const placeBelow = rect.top + rect.height / 2 < viewportHeight / 2
  placement.value = placeBelow ? 'below' : 'above'

  let x = rect.left + rect.width / 2 - bubbleRect.width / 2
  x = Math.max(padding, Math.min(x, viewportWidth - bubbleRect.width - padding))

  let y = placeBelow ? rect.bottom + padding : rect.top - padding - bubbleRect.height
  const minY = padding
  const maxY = Math.max(minY, viewportHeight - bubbleRect.height - padding - safeInset)
  y = Math.max(minY, Math.min(y, maxY))

  bubbleStyle.value = {
    transform: `translate3d(${Math.round(x)}px, ${Math.round(y)}px, 0)`,
  }

  const targetCenter = rect.left + rect.width / 2
  const arrowX = Math.max(20, Math.min(targetCenter - x, bubbleRect.width - 20))
  arrowStyle.value = { left: `${Math.round(arrowX)}px` }
  ready.value = true
  return true
}

function focusNext() {
  if (tour.active) nextButton.value?.focus()
}

async function refresh() {
  const ok = await measure()
  if (ok) focusNext()
}

function onKeydown(event) {
  if (!tour.active) return
  if (event.key === 'Escape') {
    event.preventDefault()
    tour.finish()
  }
}

function onSplashRemoved() {
  tour.schedule()
}

watch([() => tour.active, () => tour.index], async ([active]) => {
  ready.value = false
  if (!active) return
  await refresh()
})

watch(() => route.path, async (path) => {
  if (path !== '/') {
    if (replayTimer) clearTimeout(replayTimer)
    replayTimer = null
    tour.cancel()
    return
  }
  await nextTick()
  if (tour.replayRequested) {
    replayTimer = setTimeout(() => {
      replayTimer = null
      tour.consumeReplay()
    }, 250)
    return
  }
  if (tour.active) await refresh()
})

onMounted(() => {
  window.addEventListener('rivesli:splash-removed', onSplashRemoved)
  window.addEventListener('resize', refresh)
  window.addEventListener('orientationchange', refresh)
  window.addEventListener('keydown', onKeydown)
  if (route.path === '/') {
    if (tour.replayRequested) tour.consumeReplay()
    else tour.schedule()
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('rivesli:splash-removed', onSplashRemoved)
  window.removeEventListener('resize', refresh)
  window.removeEventListener('orientationchange', refresh)
  window.removeEventListener('keydown', onKeydown)
  if (replayTimer) clearTimeout(replayTimer)
  tour.cancel()
})
</script>

<template>
  <Teleport to="body">
    <div v-if="tour.active && step" class="tour-root">
      <div class="tour-blocker" aria-hidden="true"></div>
      <div
        class="tour-hole"
        :class="{ 'is-ready': ready }"
        :style="holeStyle"
        aria-hidden="true"
      ></div>
      <section
        ref="bubble"
        class="card tour-bubble"
        :class="[`tour-bubble--${placement}`, { 'is-ready': ready }]"
        :style="bubbleStyle"
        role="dialog"
        aria-modal="true"
        aria-labelledby="tour-title"
        aria-describedby="tour-text"
      >
        <span class="tour-arrow" :style="arrowStyle" aria-hidden="true"></span>
        <div class="tour-copy" aria-live="polite">
          <p class="tour-counter">{{ tour.index + 1 }} / {{ steps.length }}</p>
          <h2 id="tour-title">{{ step.title }}</h2>
          <p id="tour-text">{{ step.text }}</p>
        </div>
        <div class="tour-actions">
          <button type="button" class="tour-skip" @click="tour.finish()">Passer</button>
          <button ref="nextButton" type="button" class="btn" @click="tour.next()">
            {{ isLast ? 'Terminer' : 'Suivant' }}
          </button>
        </div>
      </section>
      <div ref="safeArea" class="tour-safe-probe" aria-hidden="true"></div>
    </div>
  </Teleport>
</template>

<style scoped>
.tour-root {
  position: fixed; inset: 0; z-index: 1000; pointer-events: none;
}
.tour-blocker {
  position: absolute; inset: 0; pointer-events: auto;
}
.tour-hole {
  position: absolute; left: 0; top: 0;
  border-radius: var(--radius-md);
  box-shadow: 0 0 0 9999px var(--tour-overlay);
  opacity: 0; pointer-events: auto;
  transition:
    transform var(--motion-duration-base) ease,
    opacity var(--motion-duration-base) ease;
}
.tour-hole.is-ready { opacity: 1; }
.tour-bubble {
  position: absolute; left: 0; top: 0;
  width: min(320px, calc(100vw - 24px));
  display: flex; flex-direction: column; gap: 12px;
  opacity: 0; pointer-events: none;
  box-shadow: 0 12px 30px var(--tour-shadow);
  transition:
    transform var(--motion-duration-base) ease,
    opacity var(--motion-duration-base) ease;
}
.tour-bubble.is-ready { opacity: 1; pointer-events: auto; }
.tour-counter { margin: 0; color: var(--muted); font-size: 12px; font-weight: 600; }
.tour-copy h2 { margin: 4px 0 6px; }
.tour-copy p:last-child { margin: 0; color: var(--muted); }
.tour-actions { display: flex; gap: 8px; justify-content: flex-end; }
.tour-skip {
  min-height: 44px; padding: 0 12px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--surface); color: var(--muted); font-weight: 600;
}
.tour-arrow {
  position: absolute; width: 14px; height: 14px;
  background: var(--surface); border: 1px solid var(--border);
  transform: translateX(-50%) rotate(45deg);
  pointer-events: none;
}
.tour-bubble--above .tour-arrow { transform: translateX(-50%) rotate(225deg); }
.tour-bubble--below .tour-arrow {
  top: -8px;
  animation: tour-bounce-up var(--motion-duration-slow) ease-in-out infinite alternate;
}
.tour-bubble--above .tour-arrow {
  bottom: -8px;
  animation: tour-bounce-down var(--motion-duration-slow) ease-in-out infinite alternate;
}
.tour-safe-probe {
  position: absolute; left: 0; right: 0; bottom: 0;
  height: env(safe-area-inset-bottom); pointer-events: none;
}
@keyframes tour-bounce-up {
  from { transform: translateX(-50%) rotate(45deg) translateY(0); }
  to { transform: translateX(-50%) rotate(45deg) translateY(-4px); }
}
@keyframes tour-bounce-down {
  from { transform: translateX(-50%) rotate(225deg) translateY(0); }
  to { transform: translateX(-50%) rotate(225deg) translateY(4px); }
}
@media (prefers-reduced-motion: reduce) {
  .tour-hole, .tour-bubble { transition-duration: 1ms; }
  .tour-arrow { animation: none; }
}
</style>
