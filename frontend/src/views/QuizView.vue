# =============================================================================
# Fichier: QuizView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue affichant les questions du QCM une par une avec choix A-B-C-D.
# =============================================================================
<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { quizzes } from '@/api/quizzes'
import { formatDate } from '@/utils/summary'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import Tag from '@/components/Tag.vue'

const router = useRouter()
const items = ref([])
const error = ref('')
const loading = ref(false)

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = await quizzes.list()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function removeQuiz(id) {
  if (!window.confirm('Supprimer ce QCM ?')) return
  try {
    await quizzes.remove(id)
    items.value = items.value.filter((quiz) => quiz.id !== id)
  } catch (err) {
    error.value = err.message
  }
}

onMounted(load)
</script>

<template>
  <PageHeader eyebrow="Révisions" title="QCM" />

  <ErrorState v-if="error" :message="error" />

  <section class="card stack">
    <p v-if="loading" class="hint">Chargement...</p>
    <template v-else>
      <article v-for="quiz in items" :key="quiz.id" class="quiz-item">
        <button class="open" @click="router.push(`/qcm/${quiz.id}`)">
          <span class="title">{{ quiz.titre }}</span>
          <span class="meta">{{ formatDate(quiz.created_at) }}</span>
        </button>
        <div class="side">
          <Tag
            :label="quiz.status === 'pret' ? `Score ${quiz.best_score ?? '-'} / ${quiz.questions.length || 10}` : quiz.status"
            :tone="quiz.status === 'pret' ? 'success' : quiz.status === 'echec' ? 'danger' : 'warning'"
          />
          <button class="remove" @click="removeQuiz(quiz.id)" aria-label="Supprimer le QCM">Supprimer</button>
        </div>
      </article>
      <EmptyState
        v-if="!items.length"
        title="Aucun QCM"
        message="Génère un QCM depuis une fiche prête."
      >
        <Button to="/resumes" variant="secondary">Voir mes résumés</Button>
      </EmptyState>
    </template>
  </section>
</template>

<style scoped>
.quiz-item { display: flex; align-items: center; gap: 10px; padding: 10px 0; border-top: 1px solid var(--border); }
.quiz-item:first-of-type { border-top: 0; }
.open { flex: 1; min-height: 44px; display: flex; flex-direction: column; gap: 2px; align-items: flex-start; border: 0; background: transparent; text-align: left; color: var(--ink); }
.title { font-weight: 600; }
.meta { color: var(--faint); font-size: 12px; }
.side { display: flex; flex-direction: column; gap: 6px; align-items: flex-end; }
.remove { min-height: 44px; padding: 0 8px; border: 1px solid var(--danger-border); border-radius: var(--radius-sm); background: var(--danger-soft); color: var(--danger); font-size: 12px; font-weight: 600; }
</style>
