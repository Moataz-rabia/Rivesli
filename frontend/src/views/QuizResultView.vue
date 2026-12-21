# =============================================================================
# Fichier: QuizResultView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue affichant le score final et les questions ratées avec corrections.
# =============================================================================
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { quizzes } from '@/api/quizzes'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import ErrorState from '@/components/ErrorState.vue'
import SaveProgressBanner from '@/components/SaveProgressBanner.vue'

const route = useRoute()
const quiz = ref(null)
const error = ref('')

onMounted(async () => {
  try {
    quiz.value = await quizzes.get(route.params.id)
  } catch (err) {
    error.value = err.message
  }
})

const wrongAnswers = computed(() => {
  if (!quiz.value?.questions) return []
  return quiz.value.questions
    .map((question, index) => ({ question, index, answer: quiz.value.last_answers?.[index] }))
    .filter((entry) => entry.answer !== entry.question.bonne_reponse)
})
</script>

<template>
  <PageHeader eyebrow="Résultat" :title="quiz?.titre || 'QCM'" back back-to="/qcm" />
  <SaveProgressBanner />
  <ErrorState v-if="error" :message="error" />

  <template v-if="quiz">
    <section class="card stack">
      <h2>{{ quiz.last_score ?? 0 }} sur {{ quiz.questions.length }}</h2>
      <p class="muted">Meilleur score : {{ quiz.best_score ?? 0 }} / {{ quiz.questions.length }}</p>
    </section>

    <section v-if="wrongAnswers.length" class="card stack">
      <h2>Questions ratées</h2>
      <article v-for="entry in wrongAnswers" :key="entry.index" class="wrong">
        <p class="question">{{ entry.question.enonce }}</p>
        <p class="muted">Ta réponse : {{ entry.answer == null ? 'Aucune' : entry.question.choix[entry.answer] }}</p>
        <p><strong>Bonne réponse :</strong> {{ entry.question.choix[entry.question.bonne_reponse] }}</p>
        <p class="muted">{{ entry.question.explication }}</p>
      </article>
    </section>

    <div class="row">
      <Button :to="`/qcm/${quiz.id}`">Refaire</Button>
      <Button to="/resumes" variant="secondary">Retour</Button>
    </div>
  </template>
</template>

<style scoped>
.wrong { padding-top: 10px; border-top: 1px solid var(--border); }
.wrong:first-of-type { border-top: 0; padding-top: 0; }
.question { margin: 0 0 4px; font-weight: 600; }
</style>
