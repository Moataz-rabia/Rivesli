# =============================================================================
# Fichier: home.js
# Projet: Rivesli - Application de révision en français
# Description: Fonctions API pour les ressources statiques de l'accueil.
# =============================================================================
import { api } from './client'

export const home = {
  get: () => api('/home'),
}
