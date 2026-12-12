<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { linkedSite, plan, sites } from '../atlas'
import clips from '../atlas-clips.json'
import { paused } from '../landscape'
import Icon from './Icon.vue'
import AtlasMove from './AtlasMove.vue'

defineProps<{ busy: boolean }>()
defineEmits<{ ask: [question: string] }>()

const narrow = matchMedia('(max-width: 760px) and (min-height: 521px), (max-width: 509px)')
const reduced = matchMedia('(prefers-reduced-motion: reduce)')
const portrait = ref(narrow.matches)
const layout = computed(() => portrait.value ? 'tall' : 'wide')
const labels = computed(() => plan(layout.value))
const base = computed(() => '/atlas/' + layout.value + '/')
const selected = ref(-1)
const current = computed(() => sites[selected.value])
const region = ref<HTMLElement>()
const title = ref<HTMLElement>()
const near = ref(false)
const loaded = ref(false)
const previous = ref('')
const failed = ref(false)
const moving = ref(false)
const crossfade = ref(false)
let approach: IntersectionObserver | undefined

function allowCamera() {
  const net = (navigator as Navigator & { connection?: { saveData?: boolean; effectiveType?: string } }).connection
  return !reduced.matches && !paused.value && !net?.saveData
    && !net?.effectiveType?.endsWith('2g') && !matchMedia('(prefers-reduced-data: reduce)').matches
}

function stop() {
  moving.value = false
}

function skip() {
  stop()
  title.value?.focus({ preventScroll: true })
}

function orient() {
  stop()
  previous.value = ''
  portrait.value = narrow.matches
  loaded.value = failed.value = false
}

function readLink() {
  if (new URLSearchParams(location.search).has('story')) return
  const i = linkedSite()
  if (i >= 0) {
    if (i !== selected.value) void choose(i, true)
  } else {
    stop()
    previous.value = ''
    selected.value = -1
  }
}

onMounted(() => {
  readLink()
  window.addEventListener('hashchange', readLink)
  reduced.addEventListener('change', stop)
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
  window.removeEventListener('hashchange', readLink)
  reduced.removeEventListener('change', stop)
  narrow.removeEventListener('change', orient)
  approach?.disconnect()
})

async function choose(index: number, restoring = false) {
  const overview = !current.value
  if (current.value && loaded.value && !moving.value) previous.value = current.value.id
  moving.value = overview && !restoring && allowCamera() && clips.includes(layout.value + '/' + sites[index]?.id)
  crossfade.value = !moving.value && !restoring
  loaded.value = failed.value = false
  selected.value = (index + sites.length) % sites.length
  if (!restoring) history.replaceState(history.state, '', '#map/' + current.value!.id)
  await nextTick()
  if (!region.value) return
  if (overview || restoring) {
    title.value?.focus({ preventScroll: true })
    const bounds = region.value!.getBoundingClientRect()
    if (restoring || bounds.top < 0 || bounds.bottom > innerHeight) {
      region.value?.scrollIntoView({
        block: 'center', behavior: restoring || paused.value || reduced.matches ? 'instant' : 'smooth',
      })
    }
  }
}

async function reset() {
  if (!current.value) return
  stop()
  previous.value = ''
  const place = current.value.id
  history.replaceState(history.state, '', '#map')
  selected.value = -1
  await nextTick()
  region.value?.querySelector<HTMLButtonElement>('[data-site="' + place + '"]')?.focus({ preventScroll: true })
}
</script>

<template>
  <section ref="region" id="map" aria-labelledby="model-title" :class="{ still: paused }"
    @keydown.esc="reset" @keydown.left="current && choose(selected - 1)" @keydown.right="current && choose(selected + 1)">
    <header>
      <h2 ref="title" id="model-title" tabindex="-1" aria-live="polite">
        <template v-if="current">{{ current.name }}</template>
        <template v-else>The town in <i>miniature</i></template>
      </h2>
      <button v-if="current" type="button" class="ask-map" :disabled="busy" @click="$emit('ask', current.question)">
        <span>{{ current.question }}</span><Icon name="arrow-ne" :size="21" />
      </button>
      <div v-else class="hint"><Icon name="pin" :size="19" /> Choose a landmark for a closer look.</div>
    </header>
    <div class="relief" :class="{ portrait }">
      <img v-if="near" :src="base + 'town.webp'" :alt="current ? '' : 'Illustrated model of Camerino on its ridge'" decoding="async">
      <template v-if="current">
        <img v-if="previous && !failed" :src="base + previous + '.webp'" alt="">
        <img :key="current.id" :src="base + current.id + '.webp'" :alt="'Model of ' + current.name"
          class="detail" :class="{ loaded: loaded && (!moving || paused), crossfade }" @load="loaded = true" @error="failed = true">
        <AtlasMove v-if="moving && !paused" :src="base + current.id + '.mp4'" @finish="stop" @skip="skip" />
        <button class="back" type="button" @click="reset"><Icon name="arrow-left" :size="19" /> Town map</button>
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

<style scoped>
#map {
  border-top: 1px solid #bfaf91; padding-block: clamp(32px, 4.8vw, 82px) clamp(28px, 3.8vw, 62px);
  text-align: left; scroll-margin-top: 16px;
}
header, .ask-map, .hint, .place, .back, .arrows, .attribution { display: flex; align-items: center }
header { gap: 20px; justify-content: space-between; margin-bottom: clamp(24px, 2.6vw, 46px); min-height: 65px }
h2 { outline: none; font: 500 clamp(43px, 4.25vw, 76px)/1 var(--serif); letter-spacing: -.05em; text-wrap: balance }
i { color: #985328 }
.hint { color: #445563; font-size: clamp(14px, 1.1vw, 19px); gap: 9px }
.hint :deep(svg) { color: #985328 }
.ask-map {
  gap: 18px; border-radius: 40px; padding: 8px 9px 8px 24px; color: var(--ivory); background: var(--ink-blue);
  min-height: 54px; text-align: left; max-width: 48%; font-size: clamp(15px, 1.1vw, 18px);
  line-height: 1.33; text-wrap: balance; justify-content: space-between;
}
.ask-map :deep(svg) {
  box-sizing: content-box; padding: 10px; background: var(--gold); border-radius: 50%; color: var(--ink-blue);
  transition: transform .42s var(--ease-out-expo); flex: none;
}
.ask-map:hover :deep(svg) { transform: rotate(45deg) }
.relief {
  position: relative; container-type: size; isolation: isolate; overflow: hidden;
  border-radius: 5px; width: 100%; aspect-ratio: 11 / 5; background: #d7cdaf;
  outline: 1px solid #bc976e99; outline-offset: 6px;
}
.relief.portrait { aspect-ratio: 22 / 27 }
img, .threads { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none }
.threads { stroke: var(--ivory); stroke-width: 1.75; filter: drop-shadow(0 1px 2px #2c2018b3) }
.relief button { cursor: pointer; font-weight: 570; min-height: 44px }
[data-site] {
  position: absolute; translate: -50% -50%; border-radius: 32px; white-space: nowrap;
  font-size: clamp(13px, 1.02vw, 18px); letter-spacing: -.014em;
}
.place, .back, .arrows button, .problem {
  box-shadow: 0 2px 6px #2517041c, 0 9px 20px #21150738;
  border-radius: 44px; background: var(--ivory); color: var(--ink-blue);
}
.place { padding: .76em 1em .76em 1.25em; gap: .57em; line-height: 1.3 }
.spot {
  position: absolute; top: 50%; left: 50%; translate: -50% -50%; display: grid;
  place-items: center; width: 32px; height: 32px;
}
.spot::before {
  content: ''; width: 15px; height: 15px; border-radius: 50%; background: #ae4c24;
  border: 3px solid var(--ivory); box-shadow: 0 1px 4px #27110580;
}
.place, .back, .arrows button, .spot::before { transition: background .25s, color .25s, transform .38s var(--ease-out-expo) }
:is([data-site]:focus-visible, [data-site]:hover) .place, .back:hover, .arrows button:hover {
  background: var(--ink-blue); color: var(--ivory);
}
:is([data-site]:focus-visible, [data-site]:hover) .spot::before { transform: scale(1.34); background: var(--ink-blue) }
#map button:focus-visible { outline: 3px solid #0c2536; outline-offset: 3px; box-shadow: 0 0 0 6px white }
.detail { opacity: 0 }
.detail.loaded { opacity: 1 }
.back, .arrows { position: absolute; top: clamp(13px, 2vw, 36px) }
.back { left: clamp(13px, 2vw, 36px); gap: 9px; font-size: 15px; padding: 0 20px 0 16px }
.arrows { right: clamp(13px, 2vw, 36px); gap: 8px }
.arrows button { display: grid; place-items: center; width: 44px }
.problem { position: absolute; bottom: 14px; left: 50%; translate: -50%; padding: 10px 16px; white-space: nowrap }
.attribution { margin: 20px 0 0; justify-content: space-between; gap: 10px; font-size: 12px; color: #4a5b65; align-items: baseline }
.attribution :is(a, summary) { text-decoration: underline; text-underline-offset: .15em; cursor: pointer }
details { text-align: right }
details[open] { max-width: 51% }
summary { white-space: nowrap; padding: 8px 0 }
@media (min-width: 761px) and (max-width: 1020px) {
  .place { padding-inline: .85em; font-size: 12px }
  .ask-map { font-size: 14px; gap: 6px }
  h2 { font-size: 41px }
}
@media (max-width: 760px) and (min-height: 521px), (max-width: 509px) {
  #map { max-width: 515px; margin: auto }
  header { flex-direction: column; gap: 13px; text-align: center; justify-content: center; min-height: 96px }
  h2 { font-size: clamp(30px, 9.5vw, 52px) }
  .hint { gap: 5px; font-size: 14px }
  .ask-map { max-width: 100%; width: fit-content; font-size: 14px; min-height: 48px; padding: 7px 7px 7px 20px; gap: 11px }
  .ask-map :deep(svg) { padding: 9px }
  .relief { outline-offset: 3px }
  [data-site] { font-size: clamp(12px, 3.32vw, 15px) }
  .place { padding: .71em 1em; gap: .37em }
  .back { font-size: 14px; gap: 6px; padding: 0 15px 0 12px }
  .attribution { flex-direction: column; align-items: center; text-align: center; text-wrap: balance; gap: 2px; margin-top: 17px }
  details { text-align: center }
  details[open] { max-width: 100% }
}
@media (min-width: 510px) and (max-width: 1000px) and (max-height: 520px) {
  #map { padding-block: 20px; scroll-margin-top: 0 }
  header { gap: 8px; min-height: 48px; margin-bottom: 12px }
  h2 { font-size: clamp(24px, 4vw, 36px) }
  .ask-map { gap: 5px; max-width: 57%; padding: 5px 5px 5px 14px; min-height: 44px; font-size: 12px }
  .ask-map :deep(svg) { padding: 6px }
  .place, .hint { font-size: 12px }
  .place { padding: 8px 10px }
  .place :deep(svg), .hint :deep(svg) { display: none }
  .spot::before { width: 12px; height: 12px }
  .relief { outline-offset: 3px }
  .back, .arrows { top: 8px }
  .back { left: 8px; font-size: 13px; padding: 0 12px; gap: 5px }
  .arrows { right: 8px; gap: 5px }
  .attribution { margin-top: 8px }
}
@media (max-width: 381px) {
  .place :deep(svg) { display: none }
  .hint { gap: 4px; font-size: 13px }
  .hint :deep(svg) { display: none }
}
@media (prefers-reduced-motion: no-preference) {
  #map:not(.still) .detail.loaded.crossfade { transition: opacity .32s ease }
  #map:not(.still) [data-site] .place { animation: stamp .59s var(--ease-out-expo) }
}
@keyframes stamp { from { opacity: 0; transform: scale(.89) translateY(7px) } }
</style>
