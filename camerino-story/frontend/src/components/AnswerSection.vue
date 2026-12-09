<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Section } from '../types'
import { store, ask } from '../store'
import { addressLine, citations, orderedCards, sectionImages } from '../ui'
import AnswerBlock from './AnswerBlock.vue'
import SourcesRail from './SourcesRail.vue'
import MissionCard from './MissionCard.vue'
import NearbyList from './NearbyList.vue'
import BackdropCarousel from './BackdropCarousel.vue'
import Icon from './Icon.vue'

// Una scena a tutto schermo: le foto della risposta fanno da sfondo, le card stanno sopra.
const props = defineProps<{ section: Section; first: boolean; last: boolean }>()

const cites = computed(() => citations(props.section))
const cards = computed(() => orderedCards(props.section))
const images = computed(() => sectionImages(props.section))
const showPlace = computed(() => props.first && !!store.place)
const title = computed(() => props.section.question ?? store.place?.name ?? 'Camerino')
const directions = computed(() =>
  store.place ? `https://www.google.com/maps/dir/?api=1&destination=${store.place.lat},${store.place.lon}` : null,
)

const active = ref<number | null>(null)
let t: ReturnType<typeof setTimeout> | undefined
function lightUp(n: number) {
  active.value = n
  clearTimeout(t)
  t = setTimeout(() => (active.value = null), 2600)
}
</script>

<template>
  <section class="relative isolate" :aria-label="section.question ?? 'The story of this place'">
    <!-- lo sfondo resta fermo mentre si scorrono le card della scena -->
    <div class="absolute inset-0 -z-10">
      <div class="sticky top-0 h-dvh">
        <BackdropCarousel :images="images" />
      </div>
    </div>

    <div class="mx-auto flex min-h-dvh max-w-[1200px] flex-col justify-end px-4 pb-28 pt-32 sm:px-8 sm:pb-32">
      <header class="max-w-[30ch] text-white [text-shadow:0_2px_24px_rgb(0_0_0/0.45)]">
        <p v-if="showPlace && section.question" class="mb-3 flex items-center gap-1.5 text-[15px] font-medium text-white/85">
          <Icon name="pin" :size="16" />
          Near {{ store.place!.name }}
        </p>
        <h2 class="text-[clamp(2rem,5.5vw,3.5rem)] font-bold leading-[1.02] tracking-[-0.035em] text-balance">
          {{ title }}
        </h2>
        <div v-if="showPlace && !section.question" class="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-[15px] text-white/85">
          <span class="flex items-center gap-1.5"><Icon name="pin" :size="16" />{{ addressLine(store.place!.name, store.place!.display_name) }}</span>
          <a
            v-if="directions"
            :href="directions"
            target="_blank"
            rel="noopener"
            class="flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 font-semibold text-white ring-1 ring-white/30 backdrop-blur-md transition-colors hover:bg-white/25 [text-shadow:none]"
          >
            <Icon name="directions" :size="16" />
            Directions
          </a>
        </div>
      </header>

      <div class="mt-7 grid gap-3 sm:gap-4" :class="cards.length > 1 ? 'lg:grid-cols-[1.15fr_1fr]' : 'lg:max-w-[720px]'">
        <article
          v-for="(c, n) in cards"
          :key="c.position + c.title"
          class="card rise rounded-[24px] p-5 sm:p-6"
          :class="cards.length === 3 && n === 0 ? 'lg:row-span-2' : ''"
          :style="{ animationDelay: `${n * 90}ms` }"
        >
          <AnswerBlock :card="c" :cites="cites" :active="active" @cite="lightUp" />
        </article>
      </div>

      <div class="mt-3 grid gap-3 sm:mt-4 sm:gap-4" :class="first && store.nearby.length && cites.length ? 'lg:grid-cols-2' : ''">
        <div v-if="cites.length" class="card rounded-[24px] p-5">
          <SourcesRail :cites="cites" :active="active" />
        </div>
        <div v-if="first && store.nearby.length" class="card rounded-[24px] p-5">
          <NearbyList />
        </div>
      </div>

      <MissionCard v-if="store.mode === 'kids' && section.mission" :mission="section.mission" class="mt-3 sm:mt-4 lg:max-w-[720px]" />

      <div v-if="last && section.suggested_questions.length" class="mt-8">
        <h3 class="text-[13px] font-semibold text-white/80 [text-shadow:0_1px_8px_rgb(0_0_0/0.5)]">Ask next</h3>
        <ul class="mt-2.5 flex flex-wrap gap-2">
          <li v-for="q in section.suggested_questions" :key="q">
            <button
              type="button"
              class="group flex items-center gap-2 rounded-full bg-white/90 py-2.5 pl-4 pr-3 text-left text-[15px] font-medium text-ink shadow-[0_6px_20px_-8px_rgb(0_0_0/0.5)] backdrop-blur-xl transition-colors hover:bg-white disabled:opacity-50"
              :disabled="!!store.pendingQuestion"
              @click="ask(q)"
            >
              <span class="text-pretty">{{ q }}</span>
              <Icon name="plus" :size="16" class="shrink-0 text-brand transition-transform duration-300 group-hover:rotate-90" />
            </button>
          </li>
        </ul>
      </div>
    </div>
  </section>
</template>

<style scoped>
/* card in sovraimpressione: quasi opaca, così il testo si legge su qualsiasi foto */
.card {
  background: rgb(255 255 255 / 0.92);
  backdrop-filter: blur(20px) saturate(1.4);
  -webkit-backdrop-filter: blur(20px) saturate(1.4);
  box-shadow:
    0 1px 0 rgb(255 255 255 / 0.6) inset,
    0 18px 48px -20px rgb(0 0 0 / 0.55);
}
</style>
