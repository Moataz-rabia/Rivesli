# =============================================================================
# Fichier: PageHeader.vue
# Projet: Rivesli - Application de révision en français
# Description: En-tête réutilisable avec titre et éventuellement une action secondaire.
# =============================================================================
<script setup>
defineProps({
  eyebrow: { type: String, default: '' },
  title: { type: String, required: true },
  back: { type: Boolean, default: false },
  backTo: { type: String, default: '/resumes' },
  profile: { type: Boolean, default: false },
})
</script>

<template>
  <header class="page-header">
    <RouterLink v-if="back" :to="backTo" class="back" aria-label="Retour">←</RouterLink>
    <div>
      <p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p>
      <h1>{{ title }}</h1>
    </div>
    <RouterLink v-if="profile" to="/profil" class="profile" aria-label="Mon profil" data-tour="profile">
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <circle cx="12" cy="8" r="3.5" />
        <path d="M5 20a7 7 0 0 1 14 0" />
      </svg>
    </RouterLink>
  </header>
</template>

<style scoped>
.page-header { display: flex; gap: 12px; align-items: flex-start; }
.back, .profile {
  min-width: 44px; height: 44px; display: grid; place-items: center;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--surface); color: var(--primary); font-size: 20px;
}
.profile { margin-left: auto; }
.profile svg {
  width: 22px; height: 22px; fill: none; stroke: currentColor;
  stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round;
}
.eyebrow { margin: 0 0 4px; color: var(--muted); font-size: 12px; font-weight: 600; }
</style>
