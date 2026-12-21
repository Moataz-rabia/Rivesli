# =============================================================================
# Fichier: quizzes.js
# Projet: Rivesli - Application de révision en français
# Description: Fonctions API pour la gestion des QCM (génération, résultats).
# =============================================================================
import { api } from './client'

export const quizzes = {
  list: (summaryId) => api(summaryId ? `/quizzes?summary_id=${encodeURIComponent(summaryId)}` : '/quizzes'),
  get: (id) => api(`/quizzes/${id}`),
  createFromSummary: (summaryId) =>
    api(`/quizzes/from-summary/${summaryId}`, { method: 'POST' }),
  submit: (id, answers) => api(`/quizzes/${id}/submit`, { method: 'POST', body: { answers } }),
  remove: (id) => api(`/quizzes/${id}`, { method: 'DELETE' }),
}
