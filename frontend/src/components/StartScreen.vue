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
const busy = computed(() => store.starting || locating.value !== null)

// Il gioco per bambini è un sito statico a parte, in public/game (in dev /game/ non basta: serve index.html)
const GAME_URL = '/game/index.html'

// Accendere Kids apre il gioco; al ritorno Kids resta acceso e la card "Play the game" lo riapre
function toggleKids(on: boolean) {
  setMode(on ? 'kids' : 'adult')
  if (on) location.assign(GAME_URL)
}

const TRY = computed(() =>
  kids.value
    ? [
        { icon: 'castle', q: 'Who lived in the Rocca Borgesca?' },
        { icon: 'flag', q: 'What is the Corsa alla Spada?' },
        { icon: 'crown', q: 'Who were the da Varano?' },
        { icon: 'star', q: 'What’s the oldest thing in Camerino?' },
      ]
    : [
        { icon: 'flag', q: 'What is the Corsa alla Spada?' },
        { icon: 'crown', q: 'Who were the da Varano?' },
        { icon: 'castle', q: 'When was the Rocca Borgesca built?' },
        { icon: 'church', q: 'Which churches can I visit in Camerino?' },
      ],
)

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
        <span class="text-[17px] font-semibold tracking-[-0.01em]">Camerino Story</span>
      </div>
      <div class="flex items-center gap-2">
        <StampsButton />
        <KidsSwitch :model-value="kids" @update:model-value="toggleKids" />
      </div>
    </header>

    <main class="grid flex-1 items-center gap-10 pb-10 pt-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:gap-16 lg:pb-16">
      <section class="mx-auto w-full max-w-[540px] lg:mx-0">
        <h1 class="text-[clamp(2.25rem,7vw,3.5rem)] font-bold leading-[1.02] tracking-[-0.035em] text-balance">
          {{ kids ? 'What do you want to discover?' : 'Ask anything about Camerino' }}
        </h1>
        <p class="mt-4 max-w-[46ch] text-[17px] leading-relaxed text-ink-2 text-pretty">
          <template v-if="kids">Ask a question, hear the story, complete a mission and collect a stamp.</template>
          <template v-else>History, places, festivals, what to do. Answers come only from verified local sources.</template>
        </p>

        <a
          v-if="kids"
          :href="GAME_URL"
          class="mt-6 flex w-full items-center gap-3.5 rounded-2xl bg-sun-soft p-3.5 no-underline transition-colors hover:bg-[#fbe9b5]"
        >
          <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-sun text-ink">
            <Icon name="walk" :size="20" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block text-[16px] font-semibold text-sun-ink">Play the game</span>
            <span class="block text-[14px] leading-snug text-ink-2">Walk the streets of Camerino and step inside its buildings</span>
          </span>
          <Icon name="chevron-right" :size="18" class="text-sun-ink" />
        </a>

        <form class="mt-8" role="search" @submit.prevent="submit()">
          <label for="question" class="sr-only">Your question about Camerino</label>
          <div
            class="group flex h-14 items-center gap-3 rounded-2xl bg-well pl-4 pr-2 ring-1 ring-transparent transition-[box-shadow,background-color] duration-200 focus-within:bg-paper focus-within:ring-2 focus-within:ring-brand focus-within:shadow-[0_6px_20px_-8px_rgb(14_122_85/0.35)]"
          >
            <Icon name="chat" :size="20" class="text-ink-3" />
            <input
              id="question"
              v-model="question"
              type="text"
              autocomplete="off"
              enterkeyhint="go"
              :placeholder="kids ? 'Who lived in the castle?' : 'e.g. Who were the da Varano?'"
              class="h-full min-w-0 flex-1 bg-transparent text-[17px] outline-none placeholder:text-ink-3"
              :disabled="store.starting"
            />
            <button
              type="submit"
              class="flex h-10 items-center gap-1.5 rounded-xl bg-brand px-4 text-[15px] font-semibold text-white transition-colors hover:bg-brand-strong disabled:bg-well-2 disabled:text-ink-3"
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
          class="mt-3 flex items-center gap-2 rounded-full py-1.5 pl-2 pr-3.5 text-[14px] font-medium transition-colors disabled:opacity-60"
          :class="coords ? 'bg-brand-soft text-brand-ink' : 'text-ink-2 hover:bg-well'"
          :disabled="busy && locating !== 'toggle'"
          @click="toggleLocation"
        >
          <span class="flex h-6 w-6 items-center justify-center rounded-full" :class="coords ? 'bg-brand text-white' : 'bg-well-2 text-ink-2'">
            <span v-if="locating === 'toggle'" class="h-3 w-3 animate-spin rounded-full border-2 border-current/30 border-t-current" />
            <Icon v-else :name="coords ? 'check' : 'locate'" :size="14" :stroke="2.2" />
          </span>
          {{ locating === 'toggle' ? 'Finding you…' : coords ? 'Answers use your location' : 'Use my location for better answers' }}
        </button>

        <div class="mt-7 flex items-center gap-3 text-[13px] font-medium text-ink-3" aria-hidden="true">
          <span class="h-px flex-1 bg-line" />or<span class="h-px flex-1 bg-line" />
        </div>

        <button
          type="button"
          class="mt-7 flex w-full items-center gap-3.5 rounded-2xl bg-brand-soft p-3.5 text-left transition-colors hover:bg-[#d6ede2] disabled:opacity-60"
          :disabled="busy"
          @click="aroundMe"
        >
          <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand text-white">
            <span v-if="locating === 'here'" class="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
            <Icon v-else name="locate" :size="20" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block text-[16px] font-semibold text-brand-ink">{{ locating === 'here' ? 'Finding you…' : 'What can I do here?' }}</span>
            <span class="block text-[14px] leading-snug text-ink-2">The story of where you’re standing, what to see and what to do</span>
          </span>
          <Icon name="chevron-right" :size="18" class="text-brand-ink" />
        </button>
        <p v-if="geoMsg" role="status" class="mt-2 px-2 text-[14px] text-danger">{{ geoMsg }}</p>

        <h2 class="mt-10 px-2 text-[13px] font-semibold text-ink-3">Try asking</h2>
        <ul class="mt-2 divide-y divide-line">
          <li v-for="t in TRY" :key="t.q">
            <button
              type="button"
              class="flex w-full items-center gap-3.5 rounded-xl px-2 py-3 text-left transition-colors hover:bg-well disabled:opacity-60"
              :disabled="busy"
              @click="submit(t.q)"
            >
              <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-well text-ink-2">
                <Icon :name="t.icon" :size="20" />
              </span>
              <span class="min-w-0 flex-1 truncate text-[16px] font-semibold">{{ t.q }}</span>
              <Icon name="arrow-right" :size="18" class="text-ink-3" />
            </button>
          </li>
        </ul>

        <p class="mt-8 flex gap-2.5 px-2 text-[14px] leading-snug text-ink-3">
          <Icon name="verified" :size="18" class="mt-px text-brand" />
          <span>Every answer comes only from verified pages about Camerino and shows its sources. When we don’t know something, we say so.</span>
        </p>
      </section>

      <figure class="relative hidden overflow-hidden rounded-[28px] bg-well lg:block lg:aspect-[4/5] lg:max-h-[calc(100dvh-140px)]">
        <img
          src="/demo/678383f111457f272ae6caceb79fb6da4759c7a8.jpg"
          alt="Fountain in the gardens of the Rocca Borgesca, Camerino"
          class="h-full w-full object-cover"
        />
        <figcaption class="absolute inset-x-0 bottom-0 flex items-end justify-between gap-3 bg-gradient-to-t from-black/55 to-transparent p-5 pt-16 text-white">
          <span>
            <span class="block text-[17px] font-semibold">Gardens of the Rocca Borgesca</span>
            <span class="block text-[14px] text-white/80">Camerino</span>
          </span>
          <a
            href="https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/rocca-borgesca/"
            target="_blank"
            rel="noopener"
            class="rounded-full bg-black/35 px-3 py-1.5 text-[12px] font-medium text-white backdrop-blur-md hover:bg-black/50"
          >
            Photo: comune.camerino.mc.it
          </a>
        </figcaption>
      </figure>
    </main>
  </div>
</template>
