# =============================================================================
# Fichier: BottomNav.vue
# Projet: Rivesli - Application de révision en français
# Description: Barre de navigation inférieure avec les onglets Accueil, Résumés, QCM, Tâches.
# =============================================================================
<script setup>
import { useRoute } from 'vue-router'

const route = useRoute()
const tabs = [
  { to: '/', label: 'Accueil', icon: 'home', tour: 'tab-home' },
  { to: '/resumes', label: 'Résumés', icon: 'resume', tour: 'tab-resumes' },
  { to: '/qcm', label: 'QCM', icon: 'qcm', tour: 'tab-qcm' },
  { to: '/taches', label: 'Tâches', icon: 'tasks', tour: 'tab-taches' },
]

function isActive(to) {
  if (to === '/') return route.path === '/'
  return route.path === to || route.path.startsWith(`${to}/`)
}
</script>

<template>
  <nav class="nav" aria-label="Navigation principale">
    <RouterLink
      v-for="tab in tabs"
      :key="tab.to"
      :to="tab.to"
      class="tab"
      :class="{ active: isActive(tab.to) }"
      :aria-current="isActive(tab.to) ? 'page' : undefined"
      :data-tour="tab.tour"
    >
      <svg class="icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <g v-if="tab.icon === 'home'" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 10.5 12 3l9 7.5" />
          <path d="M5.5 9.8V21h13V9.8" />
        </g>
        <g v-else-if="tab.icon === 'resume'" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M7 3h7l5 5v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Z" />
          <path d="M14 3v5h5" />
          <path d="M9 13h6M9 17h6" />
        </g>
        <g v-else-if="tab.icon === 'qcm'" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="8.5" />
          <path d="m9 12 2 2 4-5" />
        </g>
        <g v-else fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <rect x="4" y="5" width="16" height="14" rx="3" />
          <path d="m9 12 2 2 4-4" />
        </g>
      </svg>
      <span>{{ tab.label }}</span>
    </RouterLink>
  </nav>
</template>

<style scoped>
.nav {
  position: fixed; bottom: 0; left: 50%; transform: translateX(-50%);
  width: 100%; max-width: 480px; display: flex;
  background: var(--surface); border-top: 1px solid var(--border);
  padding-bottom: env(safe-area-inset-bottom);
}
.tab {
  flex: 1; min-height: 56px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 4px;
  color: var(--faint); font-size: 11px; font-weight: 600;
}
.tab.active { color: var(--primary); }
.icon { width: 22px; height: 22px; display: block; }
</style>
