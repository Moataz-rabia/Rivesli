# =============================================================================
# Fichier: Button.vue
# Projet: Rivesli - Application de révision en français
# Description: Bouton réutilisable décliné en plusieurs styles (primary, secondary, success).
# =============================================================================
<script setup>
defineProps({
  variant: { type: String, default: 'primary' },
  to: { type: [String, Object], default: null },
  href: { type: String, default: null },
  type: { type: String, default: 'button' },
  disabled: { type: Boolean, default: false },
})
</script>

<template>
  <RouterLink v-if="to" :to="to" class="btn" :class="`btn--${variant}`"><slot /></RouterLink>
  <a v-else-if="href" :href="href" class="btn" :class="`btn--${variant}`"><slot /></a>
  <button v-else class="btn" :class="`btn--${variant}`" :type="type" :disabled="disabled"><slot /></button>
</template>
