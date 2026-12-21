# =============================================================================
# Fichier: ProfileView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue du profil utilisateur avec statistiques et paramètres de compte.
# =============================================================================
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useTourStore } from '@/stores/tour'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import Tag from '@/components/Tag.vue'
import ErrorState from '@/components/ErrorState.vue'

const router = useRouter()
const auth = useAuthStore()
const tour = useTourStore()
const localError = ref('')

onMounted(() => auth.ensureGuest())

const mergeText = computed(() => {
  const report = auth.mergeReport
  if (!report) return ''
  const parts = []
  if (report.summaries) parts.push(`${report.summaries} résumé${report.summaries > 1 ? 's' : ''}`)
  if (report.quizzes) parts.push(`${report.quizzes} QCM`)
  if (report.tasks) parts.push(`${report.tasks} tâche${report.tasks > 1 ? 's' : ''}`)
  return parts.length ? `Données de l’invité importées : ${parts.join(', ')}.` : ''
})

function replayTour() {
  tour.requestReplay()
  router.push('/')
}

async function logout() {
  localError.value = ''
  try {
    await auth.logout()
    router.push('/')
  } catch {
    localError.value = auth.error || 'Déconnexion impossible.'
  }
}

async function removeAccount() {
  localError.value = ''
  const label = auth.isGuest
    ? 'Supprimer tes résumés, QCM et tâches ?'
    : 'Supprimer ton compte et toutes tes données ?'
  if (!window.confirm(label)) return
  try {
    await auth.deleteAccount()
    router.push('/')
  } catch {
    localError.value = auth.error || 'Suppression impossible.'
  }
}
</script>

<template>
  <PageHeader eyebrow="Compte" title="Mon profil" back back-to="/" />

  <ErrorState v-if="auth.error && !localError" :message="auth.error" />

  <section class="card stack">
    <div class="row between">
      <h2>{{ auth.isGuest ? 'Compte invité' : 'Mon compte' }}</h2>
      <Tag :label="auth.isGuest ? 'Invité' : 'Inscrit'" :tone="auth.isGuest ? 'warning' : 'success'" />
    </div>
    <p class="muted">{{ auth.isGuest ? 'Aucun email associé.' : auth.email }}</p>
    <p v-if="mergeText" class="hint" role="status">{{ mergeText }}</p>
    <p class="hint">Tu peux utiliser Rivesli sans compte. Crée un compte seulement si tu veux retrouver tes fiches sur un autre appareil.</p>
  </section>

  <section class="card stack">
    <h2>Compte</h2>
    <template v-if="auth.isGuest">
      <Button to="/inscription">Créer un compte</Button>
      <Button to="/connexion" variant="secondary">Se connecter</Button>
    </template>
    <Button v-else variant="secondary" @click="logout">Se déconnecter</Button>
    <Button variant="secondary" @click="replayTour">Revoir le guide</Button>
    <p v-if="localError" class="error-text" role="alert">{{ localError }}</p>
  </section>

  <section class="card stack">
    <h2>Données</h2>
    <p class="hint">Cette action est définitive.</p>
    <Button variant="danger" :disabled="auth.loading" @click="removeAccount">
      {{ auth.isGuest ? 'Supprimer mes données' : 'Supprimer mon compte' }}
    </Button>
  </section>
</template>

<style scoped>
.between { justify-content: space-between; align-items: flex-start; }
</style>
