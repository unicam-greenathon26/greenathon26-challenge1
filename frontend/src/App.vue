<script setup lang="ts">
import { onMounted, watchEffect } from 'vue'
import { store, restore, dismissError } from './store'
import ArchiveView from './components/ArchiveView.vue'
import StartScreen from './components/StartScreen.vue'
import StoryView from './components/StoryView.vue'
import StoryLoading from './components/StoryLoading.vue'
import Icon from './components/Icon.vue'
import NoAnswerDialog from './components/NoAnswerDialog.vue'

watchEffect(() => {
  document.documentElement.dataset.mode = store.mode
})

function toTop() {
  window.scrollTo({ top: 0, behavior: 'instant' })
}

onMounted(() => {
  const id = new URLSearchParams(location.search).get('story')
  if (id) restore(id)
})
</script>

<template>
  <Transition name="view" mode="out-in" @after-leave="toTop">
    <StoryView v-if="store.storyId" key="story" />
    <StoryLoading v-else-if="store.starting" key="loading" />
    <ArchiveView v-else-if="store.reading" key="archive" :reading="store.reading" />
    <StartScreen v-else key="start" />
  </Transition>

  <NoAnswerDialog />

  <div class="pointer-events-none fixed inset-x-0 top-[68px] z-50 flex justify-center px-4">
    <Transition name="toast">
      <div
        v-if="store.error"
        role="alert"
        class="pointer-events-auto flex max-w-[560px] items-center gap-3 rounded-2xl bg-ink py-2 pl-4 pr-2 text-[15px] text-white shadow-[0_12px_32px_-10px_rgb(0_0_0/0.45)]"
      >
        <Icon name="info" :size="18" class="text-[#ff9b8f]" />
        <span class="flex-1">{{ store.error }}</span>
        <button v-if="store.retry" type="button" class="rounded-xl bg-white/15 px-3 py-1.5 text-[14px] font-semibold hover:bg-white/25" @click="store.retry?.()">
          Try again
        </button>
        <button type="button" class="flex h-8 w-8 items-center justify-center rounded-xl text-white/70 hover:bg-white/10 hover:text-white" aria-label="Dismiss" @click="dismissError">
          <Icon name="x" :size="16" />
        </button>
      </div>
      <div
        v-else-if="store.toast"
        role="status"
        class="flex items-center gap-2.5 rounded-full bg-ink py-2 pl-2 pr-4 text-[15px] font-medium text-white shadow-[0_12px_32px_-10px_rgb(0_0_0/0.45)]"
      >
        <span class="flex h-7 w-7 items-center justify-center rounded-full bg-brand"><Icon name="check" :size="16" :stroke="2.4" /></span>
        {{ store.toast }}
      </div>
    </Transition>
  </div>
</template>

<style>
.view-enter-active,
.view-leave-active {
  transition: opacity 0.25s ease;
}
.view-enter-from,
.view-leave-to {
  opacity: 0;
}
.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 0.2s ease,
    transform 0.45s var(--ease-out-expo);
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-10px) scale(0.98);
}
</style>
