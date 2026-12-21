# =============================================================================
# Fichier: ProgressBar.vue
# Projet: Rivesli - Application de révision en français
# Description: Barre de progression réutilisable pour le temps de lecture ou le statut.
# =============================================================================
<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: Number, required: true },
  max: { type: Number, default: 100 },
  label: { type: String, default: 'Progression' },
})

const percent = computed(() => {
  if (props.max <= 0) return 0
  return Math.min(100, Math.max(0, (props.value / props.max) * 100))
})
</script>

<template>
  <div
    class="progress"
    role="progressbar"
    :aria-valuenow="value"
    :aria-valuemin="0"
    :aria-valuemax="max"
    :aria-label="label"
  >
    <span class="fill" :style="{ transform: `scaleX(${percent / 100})` }" />
  </div>
</template>

<style scoped>
.progress {
  height: 8px; overflow: hidden;
  border-radius: 999px; background: var(--primary-soft);
}
.fill {
  display: block; width: 100%; height: 100%;
  border-radius: 999px; background: var(--primary);
  transform-origin: left center;
}
</style>
