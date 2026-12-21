# =============================================================================
# Fichier: SummariesView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue listant tous les résumés générés avec leurs statuts et métadonnées.
# =============================================================================
<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useSummariesStore } from '@/stores/summaries'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import SummaryCard from '@/components/SummaryCard.vue'
import EmptyState from '@/components/EmptyState.vue'
import ErrorState from '@/components/ErrorState.vue'

const store = useSummariesStore()
const router = useRouter()

onMounted(() => store.fetchList())

function open(id) {
  router.push(`/resumes/${id}`)
}

async function remove(id) {
  if (!window.confirm('Supprimer ce résumé ?')) return
  await store.remove(id)
}
</script>

<template>
  <PageHeader eyebrow="Fiche de révision" title="Résumés" />

  <ErrorState v-if="store.error" :message="store.error" />

  <Button to="/resumes/nouveau">Nouveau résumé</Button>

  <section class="card stack">
    <h2>Mes fiches</h2>
    <p v-if="store.loading" class="hint">Chargement...</p>
    <template v-else>
      <SummaryCard
        v-for="summary in store.items"
        :key="summary.id"
        :summary="summary"
        @open="open"
        @remove="remove"
      />
      <EmptyState
        v-if="!store.items.length"
        title="Aucun résumé"
        message="Importe un PDF pour générer ta première fiche."
      >
        <Button to="/resumes/nouveau" variant="secondary">Importer un PDF</Button>
      </EmptyState>
    </template>
  </section>
</template>
