# =============================================================================
# Fichier: main.js
# Projet: Rivesli - Application de révision en français
# Description: Point d'entrée de l'application Vue 3 - création et montage de l'instance.
# =============================================================================
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import '@fontsource-variable/inter'
import '@fontsource-variable/space-grotesk'
import './styles/tokens.css'
import './styles/base.css'
import './styles/transitions.css'
import App from './App.vue'
import router from './router'

createApp(App).use(createPinia()).use(router).mount('#app')
document.getElementById('splash')?.remove()
window.dispatchEvent(new Event('rivesli:splash-removed'))
