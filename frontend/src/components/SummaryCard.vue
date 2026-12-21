# =============================================================================
# Fichier: SummaryCard.vue
# Projet: Rivesli - Application de révision en français
# Description: Carte réutilisable affichant les informations d'un résumé (titre, date, statut).
# =============================================================================
<script setup>
import Tag from './Tag.vue'
import { formatDate, statusLabel, statusTone } from '@/utils/summary'

defineProps({
  summary: { type: Object, required: true },
})
const emit = defineEmits(['open', 'remove'])
</script>

<template>
  <article class="summary-card">
    <button class="open" @click="emit('open', summary.id)">
      <span class="title">{{ summary.titre }}</span>
      <span class="meta">{{ formatDate(summary.created_at) }}</span>
    </button>
    <div class="side">
      <Tag :label="statusLabel(summary.status)" :tone="statusTone(summary.status)" />
      <button class="remove" @click="emit('remove', summary.id)" aria-label="Supprimer le résumé">Supprimer</button>
    </div>
  </article>
</template>

<style scoped>
.summary-card {
  display: flex; align-items: center; gap: 10px; min-height: 60px;
  padding: 10px 0; border-top: 1px solid var(--border);
}
.summary-card:first-of-type { border-top: 0; }
.open {
  flex: 1; min-height: 44px; display: flex; flex-direction: column;
  gap: 2px; align-items: flex-start; border: 0; background: transparent;
  padding: 4px; text-align: left; color: var(--ink);
}
.title { font-weight: 600; }
.meta { color: var(--faint); font-size: 12px; }
.side { display: flex; flex-direction: column; gap: 6px; align-items: flex-end; }
.remove {
  min-height: 44px; padding: 0 8px; border: 1px solid var(--danger-border);
  border-radius: var(--radius-sm); background: var(--danger-soft);
  color: var(--danger); font-size: 12px; font-weight: 600;
}
</style>
