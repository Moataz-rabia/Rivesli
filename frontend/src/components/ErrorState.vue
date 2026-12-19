<script setup>
defineProps({
  message: { type: String, default: '' },
})
</script>

<template>
  <section class="error-state" role="alert">
    <strong>API indisponible</strong>
    <span>{{ message }}</span>
  </section>
</template>

<style scoped>
.error-state {
  display: flex; flex-direction: column; gap: 6px;
  padding: 14px 16px; border: 1px solid var(--danger-border);
  border-radius: var(--radius-md); background: var(--danger-soft);
  color: var(--danger);
}
</style>
