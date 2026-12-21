# =============================================================================
# Fichier: NewSummaryView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue pour le téléchargement d'un PDF de cours et déclenchement de la génération.
# =============================================================================
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useSummariesStore } from '@/stores/summaries'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import ErrorState from '@/components/ErrorState.vue'

const MAX_BYTES = 20 * 1024 * 1024
const router = useRouter()
const store = useSummariesStore()
const file = ref(null)
const localError = ref('')

function onPick(event) {
  file.value = event.target.files?.[0] || null
  localError.value = ''
}

function validate() {
  const picked = file.value
  if (!picked) return 'Choisis un PDF avant de continuer.'
  if (picked.type && picked.type !== 'application/pdf') return 'Seuls les fichiers PDF sont acceptés.'
  if (!picked.name.toLowerCase().endsWith('.pdf')) return 'Le fichier doit avoir l’extension .pdf.'
  if (picked.size > MAX_BYTES) return 'Ce PDF dépasse la limite de 20 Mo.'
  return ''
}

async function submit() {
  const problem = validate()
  if (problem) {
    localError.value = problem
    return
  }
  try {
    const created = await store.upload(file.value)
    router.push(`/resumes/${created.id}`)
  } catch {
    localError.value = store.error || 'Envoi du PDF impossible.'
  }
}
</script>

<template>
  <PageHeader eyebrow="Fiche de révision" title="Nouveau résumé" back back-to="/resumes" />

  <ErrorState v-if="store.error && !localError" :message="store.error" />

  <section class="card stack">
    <h2>Importer un cours</h2>
    <label class="field" for="pdf">Fichier PDF</label>
    <input
      id="pdf"
      class="field-input"
      type="file"
      accept="application/pdf,.pdf"
      @change="onPick"
    />
    <p class="hint">20 Mo maximum. Le PDF doit contenir du texte sélectionnable.</p>
    <p v-if="localError" class="error-text" role="alert">{{ localError }}</p>
    <Button @click="submit" :disabled="store.uploading">
      {{ store.uploading ? 'Génération...' : 'Générer la fiche' }}
    </Button>
  </section>
</template>
