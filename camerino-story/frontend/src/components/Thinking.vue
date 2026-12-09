<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

// Stato di attesa onesto: dice cosa sta succedendo, una fase alla volta.
const props = defineProps<{ steps: string[]; light?: boolean }>()
const i = ref(0)
let timer: ReturnType<typeof setInterval> | undefined
onMounted(() => (timer = setInterval(() => (i.value = Math.min(i.value + 1, props.steps.length - 1)), 1800)))
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <p role="status" aria-live="polite" class="flex items-center gap-2.5 text-[15px] font-medium" :class="light ? 'text-white' : 'text-brand-ink'">
    <span class="relative flex h-2.5 w-2.5">
      <span class="absolute inline-flex h-full w-full animate-ping rounded-full opacity-50" :class="light ? 'bg-white' : 'bg-brand'" />
      <span class="relative inline-flex h-2.5 w-2.5 rounded-full" :class="light ? 'bg-white' : 'bg-brand'" />
    </span>
    <Transition name="step" mode="out-in">
      <span :key="i">{{ steps[i] }}</span>
    </Transition>
  </p>
</template>

<style scoped>
.step-enter-active,
.step-leave-active {
  transition:
    opacity 0.25s ease,
    transform 0.4s var(--ease-out-expo);
}
.step-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.step-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
