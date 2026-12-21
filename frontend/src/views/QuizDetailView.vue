# =============================================================================
# Fichier: QuizDetailView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue affichant une question individuelle du QCM avec les réponses possibles.
# =============================================================================
<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { quizzes } from '@/api/quizzes'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import ErrorState from '@/components/ErrorState.vue'

const POLL_MS = 3000
const route = useRoute()
const router = useRouter()
const quiz = ref(null)
const error = ref('')
const loading = ref(false)
const currentIndex = ref(0)
const selected = ref(null)
const answers = ref([])
const questionTransition = ref('question-next')
let pollTimer = null

const question = computed(() => quiz.value?.questions?.[currentIndex.value] || null)
const isAnswered = computed(() => selected.value !== null)
const isCorrect = computed(() => selected.value === question.value?.bonne_reponse)
const isLast = computed(() => currentIndex.value + 1 >= (quiz.value?.questions?.length || 0))

function stopPolling() {
  if (pollTimer) clearInterval(pollTimer)
  pollTimer = null
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    quiz.value = await quizzes.get(route.params.id)
    if (quiz.value.status === 'en_cours') startPolling()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function startPolling() {
  stopPolling()
  pollTimer = setInterval(async () => {
    try {
      quiz.value = await quizzes.get(route.params.id)
      if (quiz.value.status !== 'en_cours') stopPolling()
    } catch (err) {
      error.value = err.message
      stopPolling()
    }
  }, POLL_MS)
}

function choose(index) {
  if (isAnswered.value) return
  selected.value = index
  answers.value[currentIndex.value] = index
}

async function next() {
  if (!isAnswered.value) return
  if (isLast.value) {
    const result = await quizzes.submit(quiz.value.id, answers.value)
    quiz.value = result
    router.push(`/qcm/${quiz.value.id}/resultat`)
    return
  }
  questionTransition.value = 'question-next'
  currentIndex.value += 1
  selected.value = null
}

function reset() {
  questionTransition.value = 'question-prev'
  currentIndex.value = 0
  selected.value = null
  answers.value = []
}

onMounted(load)
watch(() => route.params.id, async () => {
  reset()
  stopPolling()
  await load()
})
onUnmounted(stopPolling)
</script>

<template>
  <PageHeader eyebrow="QCM" :title="quiz?.titre || 'QCM'" back back-to="/qcm" />
  <ErrorState v-if="error" :message="error" />

  <section v-if="loading && !quiz" class="card hint">Chargement...</section>

  <section v-else-if="quiz?.status === 'en_cours'" class="card stack">
    <h2>Génération du QCM en cours...</h2>
    <p class="hint">Les questions apparaîtront automatiquement ici.</p>
  </section>

  <section v-else-if="quiz?.status === 'echec'" class="card stack">
    <h2>Génération impossible</h2>
    <p class="error-text">{{ quiz.error || 'Impossible de générer le QCM.' }}</p>
    <Button to="/resumes" variant="secondary">Retour aux résumés</Button>
  </section>

  <Transition v-else-if="question" :name="questionTransition" mode="out-in">
    <div :key="currentIndex" class="question-step">
      <p class="muted">Question {{ currentIndex + 1 }} sur {{ quiz.questions.length }}</p>
      <section class="card stack">
        <h2>{{ question.enonce }}</h2>
        <div class="choices">
          <button
            v-for="(choice, index) in question.choix"
            :key="index"
            class="choice"
            :class="{
              correct: isAnswered && index === question.bonne_reponse,
              wrong: isAnswered && selected === index && index !== question.bonne_reponse,
            }"
            @click="choose(index)"
            :disabled="isAnswered"
          >
            <span class="letter">{{ String.fromCharCode(65 + index) }}</span>
            <span>{{ choice }}</span>
          </button>
        </div>

        <div v-if="isAnswered" class="feedback" :class="isCorrect ? 'good' : 'bad'">
          <strong>{{ isCorrect ? 'Bonne réponse.' : 'Mauvaise réponse.' }}</strong>
          <p>{{ question.explication }}</p>
        </div>

        <Button v-if="isAnswered" @click="next">
          {{ isLast ? 'Voir le résultat' : 'Question suivante' }}
        </Button>
      </section>
    </div>
  </Transition>
</template>

<style scoped>
.choices { display: flex; flex-direction: column; gap: 8px; }
.choice {
  display: flex; gap: 10px; align-items: flex-start; min-height: 44px;
  padding: 10px 12px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--surface); color: var(--ink); text-align: left;
}
.choice.correct { border-color: var(--success); background: var(--success-soft); }
.choice.wrong { border-color: var(--danger-border); background: var(--danger-soft); }
.letter { min-width: 20px; font-weight: 700; color: var(--primary); }
.feedback { padding: 12px; border-radius: var(--radius-sm); }
.feedback p { margin: 6px 0 0; }
.good { background: var(--success-soft); color: var(--success); }
.bad { background: var(--danger-soft); color: var(--danger); }
</style>
