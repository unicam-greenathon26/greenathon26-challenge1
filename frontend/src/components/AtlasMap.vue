<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { plan, sites } from '../atlas'
import { paused } from '../landscape'
import Icon from './Icon.vue'

defineProps<{ busy: boolean }>()
defineEmits<{ ask: [question: string] }>()

const narrow = matchMedia('(max-width: 760px)')
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const portrait = ref(narrow.matches)
const layout = computed(() => portrait.value ? 'tall' : 'wide')
const labels = computed(() => plan(layout.value))
const base = computed(() => '/atlas/' + layout.value + '/')
const selected = ref(-1)
const current = computed(() => sites[selected.value])
const region = ref<HTMLElement>()
const back = ref<HTMLButtonElement>()
const near = ref(false)
const loaded = ref(false)
const failed = ref(false)
let approach: IntersectionObserver | undefined

function orient() {
  portrait.value = narrow.matches
  loaded.value = failed.value = false
}

onMounted(() => {
  narrow.addEventListener('change', orient)
  approach = new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) {
      near.value = true
      approach?.disconnect()
    }
  }, { rootMargin: '320px 0px' })
  approach.observe(region.value!)
})
onBeforeUnmount(() => {
  narrow.removeEventListener('change', orient)
  approach?.disconnect()
})

async function choose(index: number) {
  const overview = !current.value
  loaded.value = failed.value = false
  selected.value = (index + sites.length) % sites.length
  await nextTick()
  if (overview) {
    back.value?.focus({ preventScroll: true })
    const bounds = region.value!.getBoundingClientRect()
    if (bounds.top < 0 || bounds.bottom > innerHeight) {
      region.value?.scrollIntoView({
        block: 'center', behavior: paused.value || reduced.matches ? 'instant' : 'smooth',
      })
    }
  }
}

async function reset() {
  if (!current.value) return
  const place = current.value.id
  selected.value = -1
  await nextTick()
  region.value?.querySelector<HTMLButtonElement>('[data-site="' + place + '"]')?.focus({ preventScroll: true })
}
</script>

<template>
  <section ref="region" id="map" aria-labelledby="model-title" :class="{ still: paused }"
    @keydown.esc="reset" @keydown.left="current && choose(selected - 1)" @keydown.right="current && choose(selected + 1)">
    <header>
      <h2 id="model-title" aria-live="polite">
        <template v-if="current">{{ current.name }}</template>
        <template v-else>The town in <i>miniature</i></template>
      </h2>
      <button v-if="current" type="button" class="ask-map" :disabled="busy" @click="$emit('ask', current.question)">
        <span>{{ current.question }}</span><Icon name="arrow-ne" :size="21" />
      </button>
      <div v-else class="hint"><Icon name="pin" :size="19" /> Choose a landmark for a closer look.</div>
    </header>
    <div class="relief" :class="{ portrait }">
      <img v-if="near" :src="base + 'town.webp'" alt="Illustrated model of Camerino on its ridge" decoding="async">
      <template v-if="current">
        <img :key="current.id" :src="base + current.id + '.webp'" :alt="'Model of ' + current.name"
          class="detail" :class="{ loaded }" @load="loaded = true" @error="failed = true">
        <button ref="back" class="back" type="button" @click="reset"><Icon name="arrow-left" :size="19" /> Town map</button>
        <div class="arrows">
          <button type="button" aria-label="Previous landmark" @click="choose(selected - 1)"><Icon name="chevron-left"/></button>
          <button type="button" aria-label="Next landmark" @click="choose(selected + 1)"><Icon name="chevron-right"/></button>
        </div>
        <span v-if="failed" class="problem" role="status">Close-up unavailable</span>
      </template>
      <template v-else>
        <svg class="threads" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          <line v-for="p of labels" :key="p.id" :x1="p.x" :y1="p.y" :x2="p.dotX" :y2="p.dotY"
            vector-effect="non-scaling-stroke" />
        </svg>
        <button v-for="(p, index) of labels" :key="p.id" :data-site="p.id" type="button"
          :style="{ left: p.x + '%', top: p.y + '%' }" @click="choose(index)">
          <span class="place">{{ p.name }} <Icon name="arrow-ne" :size="15" /></span>
          <span class="spot" aria-hidden="true"
            :style="{ marginLeft: (p.dotX - p.x) + 'cqw', marginTop: (p.dotY - p.y) + 'cqh' }" />
        </button>
      </template>
    </div>
    <div class="attribution">
      <span>Illustration with estimated heights · © <a href="https://www.openstreetmap.org/copyright"
        target="_blank" rel="noopener">OpenStreetMap contributors</a></span>
      <details>
        <summary>Terrain credits</summary>
        <span>Model produced using <a href="https://registry.opendata.aws/copernicus-dem/" target="_blank"
          rel="noopener">Copernicus WorldDEM-30</a> © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH
          2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.</span>
      </details>
    </div>
  </section>
</template>
