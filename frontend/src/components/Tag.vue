# =============================================================================
# Fichier: Tag.vue
# Projet: Rivesli - Application de révision en français
# Description: Composant affichage d'un tag étiquette (succès, info, warning, danger).
# =============================================================================
<script setup>
defineProps({
  label: { type: String, required: true },
  tone: { type: String, default: 'neutral' },
})
</script>

<template>
  <span class="tag" :class="`tag--${tone}`">{{ label }}</span>
</template>

<style scoped>
.tag {
  display: inline-flex; align-items: center; min-height: 26px;
  padding: 0 10px; border-radius: 999px;
  font-size: 12px; font-weight: 600;
}
.tag--neutral { background: var(--surface); border: 1px solid var(--border); color: var(--muted); }
.tag--primary { background: var(--primary-soft); color: var(--primary-dark); }
.tag--success { background: var(--success-soft); color: var(--success); }
.tag--warning { background: var(--warning-soft); color: var(--ink); }
.tag--danger { background: var(--danger-soft); color: var(--danger); }
</style>
