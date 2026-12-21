# =============================================================================
# Fichier: SummaryDetailView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue détaillée d'un résumé avec en bref, à retenir, astuce et temps de lecture.
# =============================================================================
<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useSummariesStore } from '@/stores/summaries'
import { useTasksStore } from '@/stores/tasks'
import { quizzes } from '@/api/quizzes'
import { summaries } from '@/api/summaries'
import {
  formatDate,
  statusLabel,
  statusTone,
  summaryErrorMessage,
} from '@/utils/summary'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import Tag from '@/components/Tag.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'
import SaveProgressBanner from '@/components/SaveProgressBanner.vue'

const route = useRoute()
const router = useRouter()
const store = useSummariesStore()
const tasksStore = useTasksStore()
const generatingQuiz = ref(false)
const quizError = ref('')
const exporting = ref(false)
const exportError = ref('')
const existingQuiz = ref(null)
const addingTasks = ref(false)
const tasksMessage = ref('')
const tasksError = ref('')
const openSections = ref({})
const openPieges = ref(false)

const summary = computed(() => store.current)
const fiche = computed(() => summary.value?.fiche || null)
const sections = computed(() => fiche.value?.sections || [])
const chapterChips = computed(() => fiche.value?.chapitres?.length ? fiche.value.chapitres : sections.value.map((s) => s.titre))
const failure = computed(() =>
  summary.value?.status === 'echec' ? summaryErrorMessage(summary.value) : '',
)

function readingMinutes(value) {
  if (!value) return 1
  const text = [
    value.titre,
    ...sections.value.flatMap((section) => [
      section.titre,
      ...(section.notions || []).flatMap((notion) => [notion.titre, notion.explication, ...(notion.points || [])]),
    ]),
    ...(value.pieges_frequents || []),
    ...(value.checklist || []),
  ].filter(Boolean).join(' ')
  return Math.max(1, Math.ceil(text.length / 1200))
}

function sectionId(index) {
  return `section-${index}`
}

function openSection(index) {
  openSections.value[index] = true
  const target = document.getElementById(sectionId(index))
  if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function toggleSection(index) {
  openSections.value[index] = !openSections.value[index]
}

async function loadExistingQuiz(summaryId) {
  try {
    const items = await quizzes.list(summaryId)
    existingQuiz.value = items.find((q) => q.status !== 'echec') || null
  } catch {
    existingQuiz.value = null
  }
}

async function generateQuiz() {
  if (!summary.value) return
  quizError.value = ''
  generatingQuiz.value = true
  try {
    const quiz = await quizzes.createFromSummary(summary.value.id)
    router.push(`/qcm/${quiz.id}`)
  } catch (err) {
    quizError.value = err.message || 'Impossible de générer le QCM.'
  } finally {
    generatingQuiz.value = false
  }
}

async function exportPdf() {
  if (!summary.value) return
  exportError.value = ''
  exporting.value = true
  try {
    const blob = await summaries.exportPdf(summary.value.id)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    const name = (fiche.value?.titre || 'resume')
      .normalize('NFKD')
      .replace(/[^A-Za-z0-9_-]+/g, '-')
      .replace(/^-+|-+$/g, '') || 'resume'
    link.href = url
    link.download = `${name}.pdf`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  } catch (err) {
    exportError.value = err.message || 'Export impossible.'
  } finally {
    exporting.value = false
  }
}

async function removeSummary() {
  if (!summary.value || !window.confirm('Supprimer ce résumé ?')) return
  const ok = await store.remove(summary.value.id)
  if (ok) router.push('/resumes')
}

async function addChecklistToTasks() {
  const checklist = fiche.value?.checklist || []
  if (!checklist.length) return
  addingTasks.value = true
  tasksMessage.value = ''
  tasksError.value = ''
  try {
    await tasksStore.fetchAll()
    const existing = new Set(tasksStore.items.map((task) => (task.title || '').trim().toLowerCase()))
    let created = 0
    for (const item of checklist) {
      const title = item.trim()
      if (!title || existing.has(title.toLowerCase())) continue
      await tasksStore.add(title, { kind: 'resume' })
      existing.add(title.toLowerCase())
      created += 1
    }
    tasksMessage.value = created
      ? `${created} tâche${created > 1 ? 's' : ''} ajoutée${created > 1 ? 's' : ''} dans Tâches.`
      : 'Tous les éléments de la checklist sont déjà dans vos tâches.'
  } catch (err) {
    tasksError.value = err.message || "Impossible d'ajouter les tâches."
  } finally {
    addingTasks.value = false
  }
}

onMounted(async () => {
  await store.fetchOne(route.params.id)
  await loadExistingQuiz(route.params.id)
})
watch(
  () => route.params.id,
  async (id) => {
    openSections.value = { 0: true }
    openPieges.value = false
    tasksMessage.value = ''
    tasksError.value = ''
    quizError.value = ''
    existingQuiz.value = null
    await store.fetchOne(id)
    await loadExistingQuiz(id)
  },
  { immediate: false },
)
watch(fiche, (value) => {
  if (value) openSections.value = { 0: true }
})
onUnmounted(() => store.stopPolling())
</script>

<template>
  <PageHeader
    :eyebrow="fiche?.matiere || 'Fiche de révision'"
    :title="fiche?.titre || summary?.titre || 'Résumé'"
    back
    back-to="/resumes"
  />

  <SaveProgressBanner v-if="summary?.status === 'pret'" />

  <ErrorState v-if="store.error" :message="store.error" />

  <section v-if="store.loading && !summary" class="card hint">Chargement...</section>

  <template v-else-if="summary">
    <div class="row">
      <Tag :label="statusLabel(summary.status)" :tone="statusTone(summary.status)" />
      <Tag v-if="fiche" :label="`${readingMinutes(fiche)} min de lecture`" />
      <Tag v-if="summary.created_at" :label="formatDate(summary.created_at)" />
    </div>

    <section v-if="summary.status === 'en_cours'" class="card stack">
      <h2>Génération en cours...</h2>
      <p class="hint">La fiche apparaîtra automatiquement ici. Reviens dans quelques instants.</p>
    </section>

    <section v-else-if="summary.status === 'echec'" class="card stack">
      <h2>Génération impossible</h2>
      <p class="error-text">{{ failure }}</p>
      <Button to="/resumes/nouveau" variant="secondary">Réessayer avec un autre PDF</Button>
    </section>

    <template v-else-if="fiche">
      <section class="card stack">
        <div v-if="chapterChips.length" class="row">
          <Tag v-for="(chapter, index) in chapterChips" :key="index" :label="chapter" />
        </div>
        <p class="muted">{{ sections.length }} section{{ sections.length > 1 ? 's' : '' }} · {{ fiche.checklist?.length || 0 }} point{{ (fiche.checklist?.length || 0) > 1 ? 's' : '' }} de checklist</p>
      </section>

      <section v-if="sections.length" class="card stack">
        <h2>Sommaire</h2>
        <div class="toc">
          <button
            v-for="(section, index) in sections"
            :key="`toc-${index}`"
            class="toc-item"
            @click="openSection(index)"
          >
            <span class="toc-index">{{ index + 1 }}</span>
            <span>{{ section.titre }}</span>
          </button>
        </div>
      </section>

      <section
        v-for="(section, index) in sections"
        :id="sectionId(index)"
        :key="index"
        class="card section-card"
      >
        <button class="section-toggle" @click="toggleSection(index)" :aria-expanded="openSections[index] ? 'true' : 'false'">
          <div class="section-title">
            <span class="section-index">{{ index + 1 }}</span>
            <h2>{{ section.titre }}</h2>
          </div>
          <span class="muted">{{ openSections[index] ? 'Masquer' : 'Afficher' }}</span>
        </button>

        <Transition name="section">
          <div v-if="openSections[index]" class="stack section-body">
            <article v-for="(notion, nIndex) in section.notions" :key="nIndex" class="notion">
              <h3>{{ notion.titre }}</h3>
              <p v-if="notion.explication">{{ notion.explication }}</p>
              <ul v-if="notion.points?.length" class="list">
                <li v-for="(point, pIndex) in notion.points" :key="pIndex">{{ point }}</li>
              </ul>
              <div v-if="notion.astuce" class="astuce">
                <strong>Astuce</strong>
                <p>{{ notion.astuce }}</p>
              </div>
            </article>
          </div>
        </Transition>
      </section>

      <section v-if="fiche.pieges_frequents?.length" class="card section-card">
        <button class="section-toggle" @click="openPieges = !openPieges" :aria-expanded="openPieges ? 'true' : 'false'">
          <div class="section-title">
            <h2>Pièges fréquents</h2>
            <Tag :label="String(fiche.pieges_frequents.length)" />
          </div>
          <span class="muted">{{ openPieges ? 'Masquer' : 'Afficher' }}</span>
        </button>
        <Transition name="section">
          <ul v-if="openPieges" class="list section-body">
            <li v-for="(item, index) in fiche.pieges_frequents" :key="index">{{ item }}</li>
          </ul>
        </Transition>
      </section>

      <section v-if="fiche.checklist?.length" class="card stack">
        <div class="row between">
          <div>
            <h2>Check-list avant le devoir</h2>
            <p class="muted">Ajoute ces points dans tes tâches pour les cocher au fur et à mesure.</p>
          </div>
          <Tag :label="String(fiche.checklist.length)" />
        </div>
        <ul class="list">
          <li v-for="(item, index) in fiche.checklist" :key="index">{{ item }}</li>
        </ul>
        <p v-if="tasksMessage" class="muted" role="status">{{ tasksMessage }}</p>
        <p v-if="tasksError" class="error-text" role="alert">{{ tasksError }}</p>
        <Button variant="secondary" @click="addChecklistToTasks" :disabled="addingTasks">
          {{ addingTasks ? 'Ajout...' : 'Ajouter toute la checklist à mes tâches' }}
        </Button>
      </section>

      <div class="actions-bar card">
        <p v-if="quizError" class="error-text" role="alert">{{ quizError }}</p>
        <p v-if="exportError" class="error-text" role="alert">{{ exportError }}</p>
        <div class="row actions">
          <Button v-if="existingQuiz" :to="`/qcm/${existingQuiz.id}`">
            Ouvrir le QCM
          </Button>
          <Button v-else @click="generateQuiz" :disabled="generatingQuiz">
            {{ generatingQuiz ? 'Génération...' : 'Générer le QCM' }}
          </Button>
          <Button variant="secondary" :disabled="exporting" @click="exportPdf">
            {{ exporting ? 'Export...' : 'Exporter en PDF' }}
          </Button>
          <Button variant="danger" @click="removeSummary">Supprimer</Button>
        </div>
      </div>
    </template>

    <EmptyState
      v-else
      title="Fiche indisponible"
      message="Aucune fiche n’est associée à ce résumé."
    />
  </template>

  <EmptyState v-else title="Résumé introuvable" message="Ce résumé n’existe pas ou a été supprimé.">
    <Button to="/resumes" variant="secondary">Retour aux résumés</Button>
  </EmptyState>
</template>

<style scoped>
.list { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 8px; }
.toc { display: flex; flex-direction: column; gap: 8px; }
.toc-item {
  min-height: 44px; display: flex; align-items: center; gap: 10px;
  padding: 8px 10px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--surface); color: var(--ink); text-align: left;
}
.toc-index, .section-index {
  width: 28px; height: 28px; display: inline-grid; place-items: center;
  border-radius: 999px; background: var(--primary-soft); color: var(--primary); font-weight: 700; flex: 0 0 auto;
}
.section-card { padding: 0; overflow: hidden; }
.section-toggle {
  width: 100%; min-height: 52px; padding: 14px 16px; border: 0; background: transparent;
  display: flex; justify-content: space-between; gap: 12px; align-items: center; color: var(--ink); text-align: left;
}
.section-title { display: flex; align-items: center; gap: 10px; }
.section-body { padding: 0 16px 16px; border-top: 1px solid var(--border); }
.notion { padding-top: 12px; border-top: 1px solid var(--border); display: flex; flex-direction: column; gap: 8px; }
.notion:first-child { border-top: 0; padding-top: 12px; }
.notion h3 { font-size: 16px; line-height: 22px; }
.notion p { margin: 0; }
.astuce { padding: 12px; border-radius: var(--radius-sm); background: var(--warning-soft); }
.astuce p { margin: 6px 0 0; }
.between { justify-content: space-between; align-items: flex-start; }
.actions-bar { position: sticky; bottom: 76px; display: flex; flex-direction: column; gap: 10px; }
.actions { margin-top: 0; }
</style>
