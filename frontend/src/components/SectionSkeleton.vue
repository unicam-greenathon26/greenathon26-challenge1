<script setup lang="ts">
import StorySpread from './StorySpread.vue'

defineProps<{ question: string }>()
</script>

<template>
  <StorySpread :images="[]" aria-busy="true">
    <template #heading>
      <h2 :class="{ long: question.length > 78 }">{{ question }}</h2>
    </template>
    <p role="status">Looking for sources in the Camerino archive…</p>
    <div v-for="i in 2" :key="i" aria-hidden="true">
      <div class="shimmer mb-6 mt-10 h-8 w-3/5 rounded-lg" />
      <div class="shimmer mb-3 h-4 rounded-lg" />
      <div class="shimmer mb-3 h-4 rounded-lg" />
      <div class="shimmer h-4 w-4/5 rounded-lg" />
    </div>
  </StorySpread>
</template>
