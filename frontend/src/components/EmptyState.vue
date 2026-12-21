# =============================================================================
# Fichier: EmptyState.vue
# Projet: Rivesli - Application de révision en français
# Description: Composant affichant un état vide avec illustration et message encourageant.
# =============================================================================
<script setup>
defineProps({
  title: { type: String, required: true },
  message: { type: String, default: '' },
})
</script>

<template>
  <div class="empty">
    <h2>{{ title }}</h2>
    <p v-if="message">{{ message }}</p>
    <slot />
  </div>
</template>

<style scoped>
.empty {
  display: flex; flex-direction: column; gap: 8px; align-items: center;
  text-align: center; padding: 24px 12px;
  border: 1px dashed var(--border); border-radius: var(--radius-md);
  color: var(--muted);
}
.empty h2 { color: var(--ink); }
.empty p { margin: 0; }
</style>
