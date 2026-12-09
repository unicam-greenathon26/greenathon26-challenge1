<script setup lang="ts">
import { nextTick, watch, ref } from 'vue'
import { store, reset, showToast } from '../store'
import Icon from './Icon.vue'
import AnswerSection from './AnswerSection.vue'
import SectionSkeleton from './SectionSkeleton.vue'
import Composer from './Composer.vue'
import StampsButton from './StampsButton.vue'

const skeleton = ref<InstanceType<typeof SectionSkeleton> | null>(null)

// Nuova domanda: porta in vista la sua scena mentre la risposta arriva.
watch(
  () => store.pendingQuestion,
  async (q) => {
    if (!q) return
    await nextTick()
    ;(skeleton.value?.$el as HTMLElement | undefined)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  },
)

async function share() {
  const url = location.href
  try {
    if (navigator.share) await navigator.share({ title: 'Camerino Story', url })
    else {
      await navigator.clipboard.writeText(url)
      showToast('Link copied')
    }
  } catch {
    /* condivisione annullata */
  }
}
</script>

<template>
  <div class="min-h-dvh bg-[#081a14]">
    <header class="pointer-events-none fixed inset-x-0 top-0 z-30">
      <div class="mx-auto flex h-[64px] max-w-[1200px] items-center justify-between gap-2 px-3 sm:px-6">
        <button type="button" class="glass pointer-events-auto flex h-10 items-center gap-1 whitespace-nowrap rounded-full pl-1.5 pr-3.5 text-[15px] font-semibold" @click="reset">
          <Icon name="chevron-left" :size="22" />
          New question
        </button>
        <div class="pointer-events-auto flex items-center gap-2">
          <span v-if="store.mode === 'kids'" class="rounded-full bg-sun-soft px-2.5 py-1 text-[12px] font-semibold text-sun-ink">Kids</span>
          <StampsButton />
          <button type="button" class="glass flex h-10 w-10 items-center justify-center rounded-full" aria-label="Share this story" @click="share">
            <Icon name="share" :size="18" />
          </button>
        </div>
      </div>
    </header>

    <main>
      <AnswerSection
        v-for="(s, i) in store.sections"
        :key="s.id"
        :section="s"
        :first="i === 0"
        :last="i === store.sections.length - 1 && !store.pendingQuestion"
      />
      <SectionSkeleton v-if="store.pendingQuestion" ref="skeleton" :question="store.pendingQuestion" />
    </main>
    <Composer />
  </div>
</template>

<style scoped>
.glass {
  color: white;
  background: rgb(0 0 0 / 0.35);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  transition: background-color 0.2s ease;
}
.glass:hover {
  background: rgb(0 0 0 / 0.5);
}
</style>
