# =============================================================================
# Fichier: vite.config.js
# Projet: Rivesli - Application de révision en français
# Description: Configuration de Vite (serveur, proxie, build) pour le projet Rivesli.
# =============================================================================
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    port: 5173,
    // Front calls /api/... and Vite forwards it to FastAPI (no CORS pain in dev)
    proxy: { '/api': 'http://localhost:8000' },
  },
})
