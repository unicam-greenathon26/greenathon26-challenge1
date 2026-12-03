<script setup lang="ts">
import BackdropCarousel from './BackdropCarousel.vue'
import Thinking from './Thinking.vue'

// Scena in attesa: stessa impaginazione di AnswerSection, con le card in caricamento.
withDefaults(defineProps<{ question: string; steps?: string[] }>(), {
  steps: () => ['Searching verified pages…', 'Reading what they say…', 'Writing your answer…'],
})
</script>

<template>
  <section class="relative isolate" aria-busy="true">
    <div class="absolute inset-0 -z-10">
      <div class="sticky top-0 h-dvh"><BackdropCarousel :images="[]" /></div>
    </div>
    <div class="mx-auto flex min-h-dvh max-w-[1200px] flex-col justify-end px-4 pb-28 pt-32 sm:px-8 sm:pb-32">
      <h2 class="max-w-[30ch] text-[clamp(2rem,5.5vw,3.5rem)] font-bold leading-[1.02] tracking-[-0.035em] text-white text-balance">
        {{ question }}
      </h2>
      <Thinking light class="mt-5" :steps="steps" />
      <div class="mt-7 grid gap-3 sm:gap-4 lg:grid-cols-[1.15fr_1fr]">
        <div v-for="n in 2" :key="n" class="flex gap-4 rounded-[24px] bg-white/90 p-5 sm:p-6">
          <div class="shimmer h-10 w-10 shrink-0 rounded-xl" />
          <div class="flex-1 space-y-2.5 pt-1">
            <div class="shimmer h-3 w-1/4 rounded-md" />
            <div class="shimmer h-5 w-1/2 rounded-md" />
            <div class="shimmer h-4 w-full rounded-md" />
            <div class="shimmer h-4 w-11/12 rounded-md" />
            <div class="shimmer h-4 w-3/5 rounded-md" />
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
