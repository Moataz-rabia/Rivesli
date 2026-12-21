# =============================================================================
# Fichier: SaveProgressBanner.vue
# Projet: Rivesli - Application de révision en français
# Description: Banner en haut de page affichant l'état de sauvegarde automatique.
# =============================================================================
<script setup>
import { useAuthStore } from '@/stores/auth'
import Button from './Button.vue'

defineProps({
  message: {
    type: String,
    default: 'Crée un compte pour retrouver tes révisions sur tous tes appareils.',
  },
})

const auth = useAuthStore()
</script>

<template>
  <section v-if="auth.showSaveBanner" class="save-banner">
    <div class="save-banner__text">
      <strong>Sauvegarde ta progression</strong>
      <p>{{ message }}</p>
      <RouterLink class="link" to="/connexion">J’ai déjà un compte</RouterLink>
    </div>
    <div class="save-banner__actions">
      <Button to="/inscription">Créer un compte</Button>
      <button class="dismiss" aria-label="Fermer" @click="auth.dismissSaveBanner()">×</button>
    </div>
  </section>
</template>

<style scoped>
.save-banner {
  display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between;
  padding: 14px; border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--primary-soft);
}
.save-banner__text { display: flex; flex-direction: column; gap: 4px; }
.save-banner__text p { margin: 0; color: var(--muted); }
.save-banner__actions { display: flex; align-items: center; gap: 8px; }
.link { min-height: 44px; display: inline-flex; align-items: center; color: var(--primary); font-size: 12px; font-weight: 600; }
.dismiss {
  width: 44px; height: 44px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--surface); color: var(--muted); font-size: 20px;
}
</style>
