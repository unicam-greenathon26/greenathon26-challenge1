<script setup lang="ts">
import { computed, ref } from 'vue'
import { store, start, setMode } from '../store'
import Icon from './Icon.vue'
import KidsSwitch from './KidsSwitch.vue'
import StampsButton from './StampsButton.vue'

type Coords = { lat: number; lon: number }

const question = ref('')
const coords = ref<Coords | null>(null) // posizione condivisa per contestualizzare la domanda
const locating = ref<'toggle' | 'here' | null>(null)
const geoMsg = ref('')
const kids = computed(() => store.mode === 'kids')

// La foto della città si sposta appena col mouse (solo puntatori precisi, e mai con "riduci movimento")
const shift = ref({ x: 0, y: 0 })
const canShift = matchMedia('(hover: hover) and (pointer: fine)').matches && !matchMedia('(prefers-reduced-motion: reduce)').matches
function onHeroMove(e: PointerEvent) {
  if (!canShift) return
  const r = (e.currentTarget as HTMLElement).getBoundingClientRect()
  shift.value = { x: (e.clientX - r.left) / r.width - 0.5, y: (e.clientY - r.top) / r.height - 0.5 }
}
const busy = computed(() => store.starting || locating.value !== null)

// Due sezioni sono siti statici a parte in public/ (in dev /game/ non basta: serve index.html):
// il gioco per bambini e la pagina del festival, cioè l'ultima versione del repo del team (greenathon26-challenge1).
const GAME_URL = '/game/index.html'
const FESTIVAL_URL = '/festival/index.html'

// Kids = il gioco: accenderlo lo apre; lì l'interruttore è acceso e spegnerlo riporta qui in modalità normale.
// Spegnerlo qui serve solo se la pagina è già in modalità kids (?mode=kids o una storia kids riaperta).
function toggleKids(on: boolean) {
  if (on) location.assign(GAME_URL)
  else setMode('adult')
}

// Festival funziona allo stesso modo: qui è sempre spento, accenderlo apre la pagina (che ha lo stesso interruttore per tornare)
function openFestival(on: boolean) {
  if (on) location.assign(FESTIVAL_URL)
}

// Punti di partenza: un luogo vero, la sua foto e la domanda che fa partire la storia
// (sono le stesse domande d'esempio di prima: l'archivio sa rispondere).
const PLACES = computed(() => [
  {
    name: 'Rocca Borgesca',
    img: '/demo/678383f111457f272ae6caceb79fb6da4759c7a8.jpg',
    alt: 'Fountain under the trees in the gardens of the Rocca Borgesca',
    q: kids.value ? 'Who lived in the Rocca Borgesca?' : 'When was the Rocca Borgesca built?',
  },
  {
    name: 'Rocca Varano',
    img: '/demo/e43c75e2232290730e30c35b352af5a1d37fd4db.jpg',
    alt: 'The stone tower and walkway of the Rocca Varano',
    q: 'Who were the da Varano?',
  },
  {
    name: 'Corsa alla Spada',
    img: '/demo/1188e77d2b6ec4b6e04a85c6b1ad31dd3d5e4456.jpg',
    alt: 'Two runners in the colours of their Terzieri racing up a street of Camerino',
    q: 'What is the Corsa alla Spada?',
  },
  {
    name: 'Basilica of San Venanzio',
    img: '/game/assets/photos/basilica-san-venanzio.jpg',
    alt: 'The columned portico and bell tower of the Basilica of San Venanzio, with a crowd in costume',
    pos: 'object-[56%_50%]',
    q: 'Which churches can I visit in Camerino?',
  },
])

// Il browser dà la posizione solo su https o localhost (non su http://192.168.x.x)
function locate(): Promise<Coords> {
  return new Promise((resolve, reject) => {
    if (!window.isSecureContext) return reject('Location only works over https or on localhost.')
    if (!('geolocation' in navigator)) return reject('This browser can’t share your location.')
    navigator.geolocation.getCurrentPosition(
      (p) => resolve({ lat: p.coords.latitude, lon: p.coords.longitude }),
      (err) =>
        reject(
          err.code === err.PERMISSION_DENIED
            ? 'Location access is off in your browser.'
            : err.code === err.TIMEOUT
              ? 'Finding your location took too long. Try again outdoors.'
              : 'We couldn’t find your location.',
        ),
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 },
    )
  })
}

function submit(q = question.value) {
  const t = q.trim()
  if (!t || busy.value) return
  question.value = t
  start({ question: t, ...(coords.value ?? {}) })
}

// Modalità 1: la domanda, eventualmente con la posizione per una risposta più mirata
async function toggleLocation() {
  if (busy.value) return
  geoMsg.value = ''
  if (coords.value) {
    coords.value = null
    return
  }
  locating.value = 'toggle'
  try {
    coords.value = await locate()
  } catch (e) {
    geoMsg.value = `${e} You can still ask without it.`
  } finally {
    locating.value = null
  }
}

// Modalità 2: "cosa posso fare qui?" -> storia del posto in cui sei, cosa vedere e cosa fare
async function aroundMe() {
  if (busy.value) return
  geoMsg.value = ''
  locating.value = 'here'
  try {
    const c = coords.value ?? (await locate())
    locating.value = null
    start(c)
  } catch (e) {
    locating.value = null
    geoMsg.value = `${e} Ask a question instead.`
  }
}
</script>

<template>
  <div class="mx-auto flex min-h-dvh max-w-[1200px] flex-col px-5 sm:px-8">
    <header class="flex h-16 items-center justify-between gap-3 sm:h-20">
      <div class="flex items-center gap-2.5">
        <img src="/favicon.svg" alt="" class="h-8 w-8" />
        <span class="text-[17px] font-semibold tracking-[-0.01em] max-[480px]:sr-only">Camerino Story</span>
      </div>
      <div class="flex items-center gap-2">
        <StampsButton />
        <KidsSwitch label="Festival" icon="flag" :model-value="false" @update:model-value="openFestival" />
        <KidsSwitch :model-value="kids" @update:model-value="toggleKids" />
      </div>
    </header>

    <main class="flex-1 pb-12">
      <!-- La città prima di tutto: una foto vera di Camerino, e sopra la sola cosa da fare -->
      <section
        class="relative isolate overflow-hidden rounded-[24px] bg-ink sm:rounded-[28px]"
        @pointermove="onHeroMove"
        @pointerleave="shift = { x: 0, y: 0 }"
      >
        <!-- all'apertura la foto arretra piano fino a fermarsi; poi segue appena il mouse -->
        <div class="hero-in absolute inset-0 -z-10">
          <img
            src="/festival/assets/photos3d/camerino.jpg"
            alt="Camerino from the air: the walled town on its ridge, with fields and hills all around"
            class="h-full w-full scale-[1.06] object-cover contrast-[1.06] saturate-[1.18] transition-transform duration-700 ease-[var(--ease-out-quart)]"
            :style="{ translate: `${shift.x * -18}px ${shift.y * -12}px` }"
          />
        </div>
        <!-- scuro solo dove sta il testo: in basso su telefono, in basso a sinistra da tablet in su -->
        <div class="absolute inset-0 -z-10 bg-gradient-to-t from-black/80 via-black/35 via-45% to-transparent to-75% sm:bg-gradient-to-tr" />
        <a
          href="https://www.corsaallaspada.it/"
          target="_blank"
          rel="noopener"
          class="absolute right-3 top-3 rounded-full bg-black/35 px-3 py-1.5 text-[12px] font-medium text-white backdrop-blur-md hover:bg-black/50 sm:right-4 sm:top-4"
        >
          Photo: Corsa alla Spada e Palio
        </a>

        <div class="flex min-h-[520px] flex-col justify-end p-5 sm:min-h-[min(76dvh,680px)] sm:p-10 lg:p-12">
          <h1 class="rise max-w-[13ch] text-[clamp(2.5rem,6.4vw,4.5rem)] font-bold leading-[0.98] tracking-[-0.035em] text-white text-balance">
            {{ kids ? 'What do you want to discover?' : 'Ask anything about Camerino' }}
          </h1>
          <p class="rise mt-4 max-w-[44ch] text-[17px] leading-relaxed text-white/85 text-pretty" style="animation-delay: 90ms">
            <template v-if="kids">Ask a question, hear the story, complete a mission and collect a stamp.</template>
            <template v-else>History, places, festivals, what to do. Answers come only from verified local sources.</template>
          </p>

          <form class="rise mt-7 w-full max-w-[640px]" style="animation-delay: 180ms" role="search" @submit.prevent="submit()">
            <label for="question" class="sr-only">Your question about Camerino</label>
            <div
              class="flex h-14 items-center gap-2 rounded-2xl bg-paper pl-4 pr-2 shadow-[0_8px_28px_-10px_rgb(0_0_0/0.55)] ring-2 ring-transparent transition-shadow duration-200 focus-within:ring-brand"
            >
              <input
                id="question"
                v-model="question"
                type="text"
                autocomplete="off"
                enterkeyhint="go"
                :placeholder="kids ? 'Who lived in the castle?' : 'Who were the da Varano?'"
                class="h-full min-w-0 flex-1 bg-transparent text-[17px] text-ink outline-none placeholder:text-ink-3"
                :disabled="store.starting"
              />
              <button
                type="submit"
                class="flex h-10 shrink-0 items-center rounded-xl bg-brand px-5 text-[15px] font-semibold text-white transition-[background-color,opacity] hover:bg-brand-strong disabled:opacity-45 disabled:hover:bg-brand"
                :disabled="!question.trim() || busy"
              >
                Ask
              </button>
            </div>
          </form>
          <button
            type="button"
            role="switch"
            :aria-checked="!!coords"
            class="rise mt-3 flex items-center gap-2 self-start rounded-full py-1.5 pl-1.5 pr-3.5 text-[14px] font-medium text-white transition-colors disabled:opacity-60"
            style="animation-delay: 240ms"
            :class="coords ? 'bg-white/20' : 'hover:bg-white/15'"
            :disabled="busy && locating !== 'toggle'"
            @click="toggleLocation"
          >
            <span class="flex h-6 w-6 items-center justify-center rounded-full" :class="coords ? 'bg-brand text-white' : 'bg-white/20 text-white'">
              <span v-if="locating === 'toggle'" class="h-3 w-3 animate-spin rounded-full border-2 border-current/30 border-t-current" />
              <Icon v-else :name="coords ? 'check' : 'locate'" :size="14" :stroke="2.2" />
            </span>
            {{ locating === 'toggle' ? 'Finding you…' : coords ? 'Answers use your location' : 'Use my location for better answers' }}
          </button>
        </div>
      </section>

      <div class="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
        <button
          type="button"
          class="flex h-11 items-center gap-2.5 rounded-full bg-well pl-1.5 pr-4 text-[15px] font-semibold transition-colors hover:bg-well-2 disabled:opacity-60"
          :disabled="busy"
          @click="aroundMe"
        >
          <span class="flex h-8 w-8 items-center justify-center rounded-full bg-brand text-white">
            <span v-if="locating === 'here'" class="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white/40 border-t-white" />
            <Icon v-else name="locate" :size="16" />
          </span>
          {{ locating === 'here' ? 'Finding you…' : 'What can I do here?' }}
        </button>
        <p class="text-[14px] leading-snug text-ink-2">The story of where you’re standing, what to see and what to do</p>
      </div>
      <p v-if="geoMsg" role="status" class="mt-2 text-[14px] text-danger">{{ geoMsg }}</p>

      <section class="mt-12" aria-labelledby="places-title">
        <h2 id="places-title" class="text-[22px] font-semibold tracking-[-0.015em]">
          {{ kids ? 'Pick a place to start' : 'Start with a place' }}
        </h2>
        <ul class="mt-4 grid grid-cols-2 gap-x-3 gap-y-6 sm:gap-x-4 lg:grid-cols-4">
          <li v-for="p in PLACES" :key="p.name">
            <button type="button" class="group block w-full text-left disabled:opacity-60" :disabled="busy" @click="submit(p.q)">
              <span class="block aspect-[4/5] overflow-hidden rounded-2xl bg-well">
                <img
                  :src="p.img"
                  :alt="p.alt"
                  loading="lazy"
                  class="h-full w-full object-cover transition-transform duration-500 ease-[var(--ease-out-expo)] group-hover:scale-[1.04]"
                  :class="p.pos"
                />
              </span>
              <span class="mt-2.5 block text-[16px] font-semibold leading-snug">{{ p.name }}</span>
              <span class="mt-0.5 block text-[14px] leading-snug text-ink-2">{{ p.q }}</span>
            </button>
          </li>
        </ul>
        <p class="mt-5 text-[12px] text-ink-3">
          Photos:
          <a href="https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/" target="_blank" rel="noopener" class="underline hover:text-ink-2">comune.camerino.mc.it</a>,
          <a href="https://www.corsaallaspada.it/di-corsa-a-camerino/" target="_blank" rel="noopener" class="underline hover:text-ink-2">corsaallaspada.it</a>,
          <a href="https://www.corsaallaspada.it/" target="_blank" rel="noopener" class="underline hover:text-ink-2">Associazione Corsa alla Spada e Palio</a>
        </p>
      </section>

      <p class="mt-10 max-w-[62ch] text-[14px] leading-relaxed text-ink-3">
        Every answer comes only from verified pages about Camerino and shows its sources. When we don’t know something, we say so.
      </p>
    </main>
  </div>
</template>

<style scoped>
/* l'unico movimento della pagina: la città che arretra e si ferma, una volta sola */
.hero-in {
  animation: hero-in 2.2s var(--ease-out-expo) both;
}
@keyframes hero-in {
  from {
    transform: scale(1.12);
    filter: blur(6px);
  }
}
</style>
