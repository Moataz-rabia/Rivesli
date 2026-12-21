# =============================================================================
# Fichier: RegisterView.vue
# Projet: Rivesli - Application de révision en français
# Description: Vue d'inscription transformationnant l'invité en compte utilisateur.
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
  if (!form.value.email) {
    localError.value = 'Renseigne ton adresse email.'
    return
  }
  if (form.value.password.length < 8) {
    localError.value = 'Le mot de passe doit contenir au moins 8 caractères.'
    return
  }
  try {
    await auth.register(form.value)
    router.push('/profil')
  } catch {
    localError.value = auth.error || 'Création du compte impossible.'
  }
}
</script>

<template>
  <PageHeader eyebrow="Compte" title="Créer un compte" back back-to="/profil" />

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
        autocomplete="new-password"
        minlength="8"
        required
      />
    </div>
    <p class="hint">Au moins 8 caractères. Tu gardes le même identifiant : tes révisions sont conservées.</p>
    <p v-if="localError" class="error-text" role="alert">{{ localError }}</p>
    <Button type="submit" :disabled="auth.loading">
      {{ auth.loading ? 'Création...' : 'Créer mon compte' }}
    </Button>
    <RouterLink class="link" to="/connexion">J’ai déjà un compte</RouterLink>
  </form>
</template>

<style scoped>
.field-group { gap: 8px; }
.link { min-height: 44px; display: inline-flex; align-items: center; color: var(--primary); font-weight: 600; }
</style>
