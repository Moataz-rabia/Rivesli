# =============================================================================
# Fichier: TasksView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue de la liste des tâches avec onglets À faire / Faites / Toutes.
# =============================================================================
<script setup>
import { onMounted, ref } from 'vue'
import { useTasksStore } from '@/stores/tasks'

const store = useTasksStore()
const title = ref('')

onMounted(store.fetchAll)

async function submit() {
  if (!title.value.trim()) return
  await store.add(title.value.trim())
  title.value = ''
}
</script>

<template>
  <h1>Mes tâches</h1>

  <p v-if="store.error" class="card">API indisponible : {{ store.error }}</p>

  <div style="display: flex; gap: 8px">
    <input v-model="title" placeholder="Ajouter une tâche" @keyup.enter="submit"
           style="flex: 1; min-height: 44px; padding: 0 12px; border: 1px solid var(--border); border-radius: var(--radius-sm)" />
    <button class="btn" @click="submit">Ajouter</button>
  </div>

  <TransitionGroup name="task" tag="ul" class="task-list">
    <li v-for="t in store.items" :key="t.id" class="card task-item">
      <input type="checkbox" :checked="t.done" @change="store.toggle(t)" />
      <span :style="{ flex: 1, textDecoration: t.done ? 'line-through' : 'none' }">{{ t.title }}</span>
      <button @click="store.remove(t)" aria-label="Supprimer" style="border: 0; background: none; color: var(--faint)">✕</button>
    </li>
  </TransitionGroup>
</template>

<style scoped>
.task-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 10px; }
.task-item { display: flex; align-items: center; gap: 12px; }
</style>
