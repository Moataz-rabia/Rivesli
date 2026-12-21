<script setup>
import { useRoute } from 'vue-router'
import BottomNav from '@/components/BottomNav.vue'
import TourGuide from '@/components/TourGuide.vue'
import { transitionName } from '@/router'

const route = useRoute()
</script>

<template>
  <div class="shell">
    <main class="content">
      <div class="page">
        <RouterView v-slot="{ Component }">
          <Transition :name="transitionName" mode="out-in">
            <component :is="Component" :key="route.fullPath" />
          </Transition>
        </RouterView>
      </div>
    </main>
    <BottomNav />
    <TourGuide />
  </div>
</template>

<style scoped>
.shell { max-width: 480px; min-height: 100dvh; margin: 0 auto; display: flex; flex-direction: column; }
.content { flex: 1; padding: 24px 20px 96px; }
.page { display: flex; flex-direction: column; gap: 20px; }
</style>
