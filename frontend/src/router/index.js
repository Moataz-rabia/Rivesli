# =============================================================================
# Fichier: router/index.js
# Projet: Rivesli - Application de révision en français
# Description: Configuration des routes Vue Router pour la navigation de l'app.
# =============================================================================
import { ref } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'

export const transitionName = ref('fade')

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    return { top: 0 }
  },
  routes: [
    { path: '/', name: 'home', meta: { depth: 0 }, component: () => import('@/views/HomeView.vue') },
    { path: '/resumes', name: 'resumes', meta: { depth: 0 }, component: () => import('@/views/SummariesView.vue') },
    { path: '/qcm', name: 'qcm', meta: { depth: 0 }, component: () => import('@/views/QuizView.vue') },
    { path: '/taches', name: 'taches', meta: { depth: 0 }, component: () => import('@/views/TasksView.vue') },
    { path: '/resumes/nouveau', name: 'resume-nouveau', meta: { depth: 1 }, component: () => import('@/views/NewSummaryView.vue') },
    { path: '/resumes/:id', name: 'resume-detail', meta: { depth: 1 }, component: () => import('@/views/SummaryDetailView.vue') },
    { path: '/qcm/:id', name: 'qcm-detail', meta: { depth: 1 }, component: () => import('@/views/QuizDetailView.vue') },
    { path: '/connexion', name: 'connexion', meta: { depth: 1 }, component: () => import('@/views/LoginView.vue') },
    { path: '/inscription', name: 'inscription', meta: { depth: 1 }, component: () => import('@/views/RegisterView.vue') },
    { path: '/profil', name: 'profil', meta: { depth: 1 }, component: () => import('@/views/ProfileView.vue') },
    { path: '/qcm/:id/resultat', name: 'qcm-resultat', meta: { depth: 2 }, component: () => import('@/views/QuizResultView.vue') },
  ],
})

router.afterEach((to, from) => {
  const toDepth = Number(to.meta.depth ?? 0)
  const fromDepth = Number(from.meta.depth ?? 0)
  if (toDepth === fromDepth) transitionName.value = 'fade'
  else transitionName.value = toDepth > fromDepth ? 'slide-left' : 'slide-right'
})

export default router
