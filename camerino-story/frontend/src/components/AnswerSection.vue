<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import type { Section } from '../types'
import { store, ask } from '../store'
import { addressLine, citations, orderedCards, sectionImages } from '../ui'
import AnswerBlock from './AnswerBlock.vue'
import SourcesRail from './SourcesRail.vue'
import MissionCard from './MissionCard.vue'
import NearbyList from './NearbyList.vue'
import StorySpread from './StorySpread.vue'
import Icon from './Icon.vue'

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
onBeforeUnmount(() => clearTimeout(t))
function lightUp(n: number) {
  active.value = n
  clearTimeout(t)
  t = setTimeout(() => (active.value = null), 2600)
}
</script>

<template>
  <StorySpread :images="images" :aria-label="title">
    <template #heading>
      <p class="eyeline">
        <template v-if="showPlace && section.question">
          <Icon name="pin" :size="17" /> Near {{ store.place!.name }}
        </template>
        <template v-else>
          <img src="/camerino.svg" alt="" width="31" height="28" /> Camerino Story
        </template>
      </p>
      <component :is="first ? 'h1' : 'h2'" :class="{ long: title.length > 78 }">{{ title }}</component>
      <div v-if="showPlace && !section.question" class="location">
        <span><Icon name="pin" :size="16" />{{ addressLine(store.place!.name, store.place!.display_name) }}</span>
        <a v-if="directions" :href="directions" target="_blank" rel="noopener">
          <Icon name="directions" :size="16" /> Directions
        </a>
      </div>
    </template>

    <AnswerBlock
      v-for="(card, i) of cards" :key="card.position + card.title"
      class="chapter rise" :style="{ animationDelay: i * 95 + 'ms' }"
      :card="card" :cites="cites" :active="active" @cite="lightUp"
    />
    <MissionCard v-if="store.mode === 'kids' && section.mission" :mission="section.mission" class="mt-8" />
    <SourcesRail v-if="cites.length" class="chapter" :cites="cites" :active="active" />
    <NearbyList v-if="first && store.nearby.length" class="chapter" />

    <section v-if="last && section.suggested_questions.length" class="chapter next">
      <h3>Ask next</h3>
      <ul>
        <li v-for="q in section.suggested_questions" :key="q">
          <button type="button" :disabled="!!store.pendingQuestion" @click="ask(q)">
            <span>{{ q }}</span>
            <Icon name="arrow-ne" :size="19" />
          </button>
        </li>
      </ul>
    </section>
  </StorySpread>
</template>

<style scoped>
.eyeline, .location, .location span, .location a, .next button { display: flex; align-items: center }
.eyeline {
  color: #ffda97; font-size: 12px; font-weight: 600; letter-spacing: .16em;
  text-transform: uppercase; margin-bottom: 17px; gap: 12px;
}
.location { flex-wrap: wrap; gap: 14px; margin-top: 15px; font-size: 15px }
.location span, .location a { gap: 7px }
.location a { border: 1px solid #fff9; border-radius: 24px; padding: 9px 14px; font-weight: 550 }
.location a:hover { background: #ffffff24 }
.chapter:not(:first-child) {
  margin-top: clamp(26px,2.4vw,52px); padding-top: clamp(26px,2.4vw,52px);
  border-top: 1px solid #d5ccba;
}
.next h3 { font-size: 19px; font-weight: 650; margin-bottom: 9px }
.next button {
  justify-content: space-between; gap: 13px; width: 100%; padding: 11px 0;
  font-size: 17px; font-weight: 500; text-align: left;
}
.next button:hover { color: #944822 }
.next button span { min-width: 0 }
.next button svg { flex: none; transition: transform .3s var(--ease-out-expo) }
.next button:hover svg { transform: translate(2px,-2px) }
</style>
