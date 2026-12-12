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
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    const el = skeleton.value?.$el as HTMLElement | undefined
    el?.scrollIntoView({ behavior: reduced ? 'instant' : 'smooth', block: 'start' })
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
  <div class="story-book">
    <header class="story-nav" aria-label="Story controls">
      <div class="flex items-center justify-between gap-2">
        <button type="button" class="glass pointer-events-auto flex h-10 items-center gap-1 whitespace-nowrap rounded-full pl-1.5 pr-3.5 text-[15px] font-semibold" @click="reset">
          <Icon name="chevron-left" :size="22" />
          New question
        </button>
        <div class="pointer-events-auto flex items-center gap-2">
          <span v-if="store.mode === 'kids'" class="kids-tag rounded-full bg-sun-soft px-2.5 py-1 text-[12px] font-semibold text-sun-ink">Kids</span>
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
.story-book {
  --cover-width: 44%;
  --book-pad: clamp(24px, 3.8vw, 78px);
  --color-brand: #925022;
  --color-brand-ink: #724719;
  --color-brand-soft: #fbedd1;
  --color-ink: #102a3c;
  --color-ink-2: #223b4c;
  --color-ink-3: #56636c;
  --color-well: #ede5d7;
  --color-well-2: #e5dac5;
  --color-line: #d5ccba;
  background: #fcf8ee; min-height: 100dvh;
}
.story-nav {
  position: fixed; top: 0; left: 0; z-index: 30; width: var(--cover-width);
  padding: max(env(safe-area-inset-top), 25px) var(--book-pad) 0;
  pointer-events: none;
}
.glass {
  color: white; background: #092136ac; border: 1px solid #fff8;
  backdrop-filter: blur(14px); transition: background .2s ease;
}
.glass:hover { background: #112e48 }
.story-nav :deep(:focus-visible) { outline-color: #ffcd73 }
@media (max-width: 1040px) { .kids-tag { display: none } }
@media (max-width: 860px) {
  .story-book { --cover-width: 100%; --book-pad: clamp(20px,5.5vw,48px) }
  .story-nav { padding-top: max(env(safe-area-inset-top), 15px) }
}
@media (max-width: 360px) {
  .story-nav { padding-inline: 12px }
  .story-nav .glass { font-size: 14px }
}
</style>
