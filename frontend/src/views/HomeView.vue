# =============================================================================
# Fichier: HomeView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue principale de l'accueil affichant l'objectif hebdomadaire et les actions rapides.
# =============================================================================
<script setup>
import { computed, onMounted } from 'vue'
import { useHomeStore } from '@/stores/home'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import Tag from '@/components/Tag.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import ProgressBar from '@/components/ProgressBar.vue'

const store = useHomeStore()
const formattedDate = new Intl.DateTimeFormat('fr-FR', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
}).format(new Date())
const eyebrow = formattedDate.charAt(0).toUpperCase() + formattedDate.slice(1)

const objectif = computed(() => store.data?.objectif || { fait: 0, objectif: 8 })
const continuer = computed(() => store.data?.continuer || null)
const tasks = computed(() => store.data?.taches_du_jour || [])

onMounted(() => store.load())

function formatTime(value) {
  if (!value) return ''
  return new Intl.DateTimeFormat('fr-FR', {
    hour: 'numeric',
    minute: '2-digit',
  }).format(new Date(value))
}

function kindLabel(kind) {
  if (kind === 'qcm') return 'QCM'
  if (kind === 'resume') return 'Résumé'
  return 'Tâche'
}
</script>

<template>
  <PageHeader :eyebrow="eyebrow" title="Bonjour, on révise ?" profile />

  <ErrorState v-if="store.error" :message="store.error" />

  <section class="card stack">
    <div class="row between">
      <h2>Objectif de la semaine</h2>
      <Tag :label="`${objectif.fait} / ${objectif.objectif}`" tone="primary" />
    </div>
    <p v-if="store.loading && !store.data" class="hint">Chargement...</p>
    <template v-else>
      <p class="objective">{{ objectif.fait }} / {{ objectif.objectif }} chapitres</p>
      <ProgressBar
        :value="objectif.fait"
        :max="objectif.objectif"
        label="Objectif de la semaine"
      />
    </template>
  </section>

  <section class="card stack">
    <h2>Continuer</h2>
    <template v-if="continuer">
      <div class="row between">
        <div>
          <p class="muted">{{ continuer.fiche?.matiere || 'Fiche de révision' }}</p>
          <strong>{{ continuer.fiche?.titre || continuer.titre }}</strong>
        </div>
        <Tag label="Prêt" tone="success" />
      </div>
      <Button :to="`/resumes/${continuer.id}`">Reprendre</Button>
    </template>
    <EmptyState
      v-else
      title="Aucun résumé"
      message="Génère une fiche pour la retrouver ici."
    >
      <Button to="/resumes/nouveau" variant="secondary">Nouveau résumé</Button>
    </EmptyState>
  </section>

  <section class="card stack">
    <h2>Actions rapides</h2>
    <div class="actions">
      <Button to="/resumes/nouveau" variant="secondary">Nouveau résumé</Button>
      <Button to="/qcm" variant="secondary">Générer un QCM</Button>
      <Button to="/taches" variant="secondary">Ajouter une tâche</Button>
    </div>
  </section>

  <section class="card stack">
    <div class="row between">
      <h2>Tâches du jour</h2>
      <Tag :label="`${tasks.length}`" />
    </div>
    <ul v-if="tasks.length" class="tasks">
      <li v-for="task in tasks" :key="task.id">
        <span>{{ task.title }}</span>
        <span class="meta">
          <span>{{ formatTime(task.due_at) }}</span>
          <Tag :label="kindLabel(task.kind)" />
        </span>
      </li>
    </ul>
    <EmptyState
      v-else
      title="Aucune tâche aujourd’hui"
      message="Ajoute une tâche pour la voir ici."
    />
    <Button to="/taches" variant="secondary">Voir toutes les tâches</Button>
  </section>
</template>

<style scoped>
.between { justify-content: space-between; }
.objective {
  margin: 0; font-family: var(--font-display);
  font-size: 22px; line-height: 28px;
}
.actions { display: grid; gap: 8px; }
.tasks {
  list-style: none; margin: 0; padding: 0;
  display: flex; flex-direction: column; gap: 8px;
}
.tasks li {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  min-height: 44px; padding: 8px 10px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
}
.meta { display: flex; align-items: center; gap: 6px; color: var(--muted); font-size: 12px; }
</style>
