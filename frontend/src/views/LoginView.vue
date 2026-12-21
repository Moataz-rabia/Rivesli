# =============================================================================
# Fichier: LoginView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue de connexion / inscription des utilisateurs invités ou enregistrés.
# =============================================================================
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import PageHeader from '@/components/PageHeader.vue'
import Button from '@/components/Button.vue'
import ErrorState from '@/components/ErrorState.vue'

const router = useRouter()
const auth = useAuthStore()
const form = ref({ email: '', password: '' })
const localError = ref('')

async function submit() {
  localError.value = ''
  if (!form.value.email || !form.value.password) {
    localError.value = 'Renseigne ton email et ton mot de passe.'
    return
  }
  try {
    await auth.login(form.value)
    router.push('/profil')
  } catch {
    localError.value = auth.error || 'Connexion impossible.'
  }
}
</script>

<template>
  <PageHeader eyebrow="Compte" title="Connexion" back back-to="/profil" />

  <ErrorState v-if="auth.error && !localError" :message="auth.error" />

  <form class="card stack" @submit.prevent="submit">
    <div class="stack field-group">
      <label class="field" for="email">Adresse email</label>
      <input
        id="email"
        v-model="form.email"
        class="field-input"
        type="email"
        autocomplete="email"
        required
      />
      <label class="field" for="password">Mot de passe</label>
      <input
        id="password"
        v-model="form.password"
        class="field-input"
        type="password"
        autocomplete="current-password"
        required
      />
    </div>
    <p v-if="localError" class="error-text" role="alert">{{ localError }}</p>
    <Button type="submit" :disabled="auth.loading">
      {{ auth.loading ? 'Connexion...' : 'Se connecter' }}
    </Button>
    <p class="hint">Tes résumés, QCM et tâches d’invité seront ajoutés à ton compte.</p>
    <RouterLink class="link" to="/inscription">Créer un compte</RouterLink>
  </form>
</template>

<style scoped>
.field-group { gap: 8px; }
.link { min-height: 44px; display: inline-flex; align-items: center; color: var(--primary); font-weight: 600; }
</style>
