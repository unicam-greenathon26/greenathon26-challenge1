<script setup lang="ts">
import { computed, ref } from 'vue'
import { store, start, setMode } from '../store'
import { savedOnly } from '../archive'
import { featuredPlaces } from '../places'
import { useApproach } from '../useApproach'
import { paused } from '../landscape'
import Icon from './Icon.vue'
import Wordmark from './Wordmark.vue'
import TownSky from './TownSky.vue'
import AtlasMap from './AtlasMap.vue'
import MeetPip from './MeetPip.vue'
import StampsButton from './StampsButton.vue'

type Coords = { lat: number; lon: number }

const question = ref(store.startingQuestion ?? '')
const coords = ref<Coords | null>(null) // posizione condivisa per contestualizzare la domanda
const locating = ref<'here' | null>(null)
const geoMsg = ref('')
const kids = computed(() => store.mode === 'kids')

const busy = computed(() => store.starting || locating.value !== null)

const GAME_URL = import.meta.env.BASE_URL + 'game/index.html'
const FESTIVAL_URL = import.meta.env.BASE_URL + 'festival/index.html'

const places = computed(() => featuredPlaces(kids.value))
const gallery = ref<HTMLElement>()
const nearby = useApproach(gallery, 154, 0)
const shown = ref(new Set<number>())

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

function surprise() {
  const place = places.value[Math.floor(Math.random() * places.value.length)]
  if (place) submit(place.q)
}

// "Cosa posso fare qui?": l'unico comando di posizione. Storia del posto in cui sei, cosa vedere e cosa fare;
// la posizione trovata resta e accompagna anche le domande scritte dopo.
async function aroundMe() {
  if (busy.value) return
  geoMsg.value = ''
  locating.value = 'here'
  try {
    coords.value ??= await locate()
    locating.value = null
    start(coords.value)
  } catch (e) {
    locating.value = null
    geoMsg.value = `${e} Ask a question instead.`
  }
}
</script>

<template>
  <main class="guide" :class="{ still: paused }">
    <section class="vista" id="home" aria-labelledby="town">
      <header class="masthead">
        <Wordmark />
        <nav aria-label="Explore Camerino">
          <StampsButton />
          <a class="nav-link" href="#places">Places</a>
          <a class="nav-link" href="#map">Map</a>
          <a class="nav-link" :href="FESTIVAL_URL">Festival <Icon name="arrow-ne" :size="14" /></a>
          <a class="family" :href="GAME_URL"><Icon name="gamepad" :size="21" /> Kids<span> mode</span></a>
        </nav>
      </header>

      <div class="welcome">
        <div class="region">
          <svg width="32" height="32" viewBox="0 0 40 40" fill="none" stroke="currentColor" aria-hidden="true">
            <circle cx="20" cy="20" r="13.8" />
            <path d="M10 10l20 20m0-20L10 30"/>
            <path fill="currentColor" stroke="none" d="M20 0l3.2 16.8L40 20l-16.8 3.2L20 40l-3.2-16.8L0 20l16.8-3.2z"/>
          </svg>
          <span>Le Marche, Italy</span>
        </div>
        <h1 id="town" aria-label="Camerino">
          <span v-for="(letter, i) of 'Camerino'" :key="i" :style="{ '--i': i }" aria-hidden="true">{{ letter }}</span>
        </h1>
        <p class="intro">
          {{ kids ? 'Ask a question, complete a mission and collect a stamp.' : 'Explore the people, places and traditions of this Italian hill town.' }}
        </p>
        <form class="question" role="search" @submit.prevent="submit()">
          <Icon name="spark" :stroke="1.55" :size="25" />
          <label for="question" class="sr-only">Ask a question about Camerino</label>
          <input id="question" v-model="question" type="text" autocomplete="off" enterkeyhint="go"
            :placeholder="savedOnly ? 'Search the Camerino archive…' : kids ? 'Who lived in the castle?' : 'Ask anything about Camerino…'"
            :disabled="store.starting" required />
          <button type="submit" :disabled="busy" aria-label="Ask" title="Ask">
            <Icon name="arrow-right" :size="25" :stroke="1.9" />
          </button>
        </form>
        <div class="shortcuts">
          <button type="button" :disabled="busy" @click="aroundMe">
            <span v-if="locating" class="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
            <Icon v-else name="locate" :size="18" />
            {{ locating ? 'Finding you…' : 'Use my location' }}
          </button>
          <button type="button" :disabled="busy" @click="surprise"><Icon name="dice" :size="19" /> Surprise me</button>
        </div>
        <p v-if="geoMsg" class="location-error" role="status">{{ geoMsg }}</p>
        <button v-if="kids" class="adult" type="button" :disabled="busy" @click="setMode('adult')">Switch to adult questions</button>
      </div>

      <a class="scroll-to" href="#places" aria-label="Scroll to explore">
        <span><Icon name="arrow-down" :size="19" :stroke="1.6" /></span> Scroll to explore
      </a>
      <TownSky />
    </section>
    <section id="places" aria-labelledby="places-title">
      <h2 id="places-title">Where to <i>begin?</i></h2>
      <p v-if="savedOnly">Choose a question to explore saved notes and their sources.</p>
      <p v-else>Pick a question to hear a story from the local archive.</p>
      <ul ref="gallery" class="windows">
        <li v-for="(p, i) of places" :key="p.name">
          <button type="button" :disabled="busy" @click="submit(p.q)">
            <span class="arch">
              <img v-if="nearby" :src="p.img" :alt="p.alt" decoding="async"
                :class="[p.pos, { shown: shown.has(i) }]" @load="shown.add(i)" />
              <span class="index" aria-hidden="true">0{{ i + 1 }}</span>
              <span class="open"><Icon name="arrow-ne" :size="26" /></span>
            </span>
            <strong>{{ p.name }}</strong>
            <span>{{ p.q }}</span>
          </button>
        </li>
      </ul>
      <AtlasMap :busy="busy" @ask="submit" />
      <MeetPip :game="GAME_URL" />
      <footer>
        <div>
          <p v-if="savedOnly">This demo searches saved notes on your device. Live AI answers are off.</p>
          <p v-else>Answers cite local sources. If the archive can’t answer, we’ll tell you.</p>
          <p>Illustrated skyline · Photography by
            <a href="https://www.comune.camerino.mc.it/vivere-il-comune/luoghi/" target="_blank" rel="noopener">Comune di Camerino</a>
            and <a href="https://www.corsaallaspada.it/" target="_blank" rel="noopener">Corsa alla Spada e Palio</a>
          </p>
        </div>
        <a href="#home" aria-label="Back to the top"><Icon name="arrow-up" :size="22" /></a>
      </footer>
    </section>
  </main>
</template>

<style scoped>
.guide {
  --gold: #ffd58a;
  --ivory: #fffaf0;
  --ink-blue: #102a3c;
  --serif: 'Cormorant Garamond Variable', Georgia, serif;
  --edge: clamp(24px, 5vw, 106px);
  --bottom: max(4.5svh, 24px, env(safe-area-inset-bottom));
  color: var(--ink-blue);
  background: #fcf8ee;
}
.vista {
  position: relative; isolation: isolate; display: flex; flex-direction: column;
  min-height: 100svh; padding: 0 var(--edge);
  color: var(--ivory); overflow: clip;
}
.vista :deep(:focus-visible) { outline: 2px solid var(--gold); outline-offset: 5px }
.masthead, nav, .family, .nav-link, .region, .question, .shortcuts, .shortcuts button, .scroll-to {
  display: flex; align-items: center;
}
/* Match the measured x-height of Cormorant during the font swap. */
.masthead :deep(.wordmark) { font-size-adjust: .386 }
.masthead :deep(.wordmark), .nav-link { text-shadow: 0 1px 3px #081d34e6 }
.masthead { justify-content: space-between; padding-top: max(3.9svh, 25px, env(safe-area-inset-top)); gap: 12px }
nav { font-size: 15px; font-weight: 500; gap: clamp(24px, 2.8vw, 55px) }
.nav-link { gap: 6px; min-height: 44px; position: relative }
.nav-link::after {
  content: ''; position: absolute; bottom: 4px; left: 0; width: 100%; height: 1px;
  background: var(--gold); transform: scaleX(0); transform-origin: left; transition: transform .42s var(--ease-out-expo);
}
.nav-link:hover::after { transform: scaleX(1) }
.family {
  padding: 0 22px; min-height: 46px; border-radius: 50px; background: var(--ivory); color: var(--ink-blue);
  font-weight: 600; transition: transform .35s var(--ease-out-expo), background .35s;
}
.family :deep(svg) { margin-right: 9px; transition: transform .4s var(--ease-out-expo) }
.family span { white-space: pre }
.family:hover { transform: translateY(-2px); background: var(--gold) }
.family:hover :deep(svg) { transform: rotate(-17deg) scale(1.13) }
.welcome { margin: auto 0 auto 2.5vw; padding: 65px 0 128px; position: relative; width: fit-content }
.region { gap: 14px; color: var(--gold); font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: .24em }
.region span { text-shadow: 0 0 1px #041827, 0 1px 3px #001734, 0 0 9px #0f263e }
.region::after { content: ''; width: 66px; height: 1px; background: currentColor; opacity: .8 }
h1 {
  font: 500 clamp(90px, 12.35vw, 245px)/.98 var(--serif);
  font-size-adjust: .386;
  letter-spacing: -.051em; margin: .035em 0 .11em -.035em;
  text-shadow: 0 .025em .09em #04182a70, 0 1px .028em #04182aa8;
}
.intro, .shortcuts button, .adult, .location-error {
  text-shadow: 0 0 1px #04182782, 0 1px 3px #021f36a1, 0 1px 7px #0618329e;
}
.intro { font-size: clamp(18px, 1.44vw, 26px); max-width: 35ch; text-wrap: pretty; line-height: 1.48; letter-spacing: -.012em }
.question {
  width: clamp(440px, 39vw, 700px); margin-top: clamp(25px, 4svh, 46px);
  gap: 15px; padding: 8px 8px 8px 24px; color: var(--ink-blue); background: var(--ivory); border-radius: 100px;
  box-shadow: 0 12px 30px #04182730; transition: box-shadow .35s, transform .35s;
}
.question:focus-within { box-shadow: 0 0 0 3px var(--ink-blue), 0 0 0 5px var(--gold), 0 12px 36px #001c3944; transform: translateY(-2px) }
.question input:focus-visible { outline: none }
.question button:focus-visible { outline: 2px solid var(--ink-blue); outline-offset: 3px }
.question input { height: 46px; min-width: 0; flex: 1; background: transparent; outline: none; font-size: clamp(16px,1.21vw,21px); caret-color: var(--ink-blue) }
.question input::placeholder { color: #53606a; opacity: 1 }
.question button {
  display: grid; place-items: center; width: clamp(48px, 3.55vw, 64px); aspect-ratio: 1; background: var(--gold);
  border-radius: 50%; transition: background .3s, color .3s;
}
.question button:hover, .question input:not(:placeholder-shown) + button { color: var(--ivory); background: var(--ink-blue) }
.shortcuts { gap: 22px; margin: 11px 0 0 12px; font-size: 14px; font-weight: 500 }
.shortcuts button { min-height: 44px; gap: 8px; position: relative; transition: color .25s }
.shortcuts button:hover { color: var(--gold) }
.shortcuts :deep(svg) { color: var(--gold); transition: transform .5s var(--ease-out-expo) }
.shortcuts button:hover :deep(svg) { transform: rotate(25deg) scale(1.2) }
.shortcuts::after { content: ''; height: 14px; width: 1px; background: #ffffff55; order: 1 }
.shortcuts button + button { order: 2 }
.location-error, .adult { margin-top: 6px; font-size: 15px; color: var(--ivory); max-width: 40ch }
.adult { text-decoration: underline }
.scroll-to { gap: 15px; position: absolute; bottom: var(--bottom); height: 54px; font-size: 14px; font-weight: 500 }
.scroll-to span { display: grid; place-items: center; width: 42px; height: 42px; border: 1px solid #fff8; border-radius: 50%; transition: background .3s }
.scroll-to:hover span { background: #ffffff30 }
@media (max-aspect-ratio: 6/5) {
  .welcome { margin: auto auto 0; text-align: center; padding-top: 28svh; padding-bottom: max(100px, 13svh) }
  .region, .shortcuts { justify-content: center; margin-left: 0 }
  .region::after, .region svg { display: none }
  h1 { font-size: 19vw }
  .question, .intro, .location-error { margin-inline: auto }
  .question { width: min(85vw,540px) }
}
@media (max-width: 780px) {
  .guide { --edge: 5vw; --bottom: max(18px,env(safe-area-inset-bottom)) }
  .masthead { padding-top: max(20px,env(safe-area-inset-top)) }
  .masthead :deep(.wordmark) { font-size: clamp(18px,5.45vw,24px) }
  nav { font-size: 14px; gap: 16px }
  .family span { display: none }
  .family { padding: 0 14px; min-height: 42px }
  .family :deep(svg) { margin-right: 6px }
  .region { font-size: 11px }
  h1 { margin: .085em 0 .14em -.04em; font-size: 22vw }
  .question { width: min(90vw,540px); gap: 10px; padding: 6px 6px 6px 18px; margin-top: 24px }
  .question > :deep(svg) { width: 20px }
  .question button { width: 44px }
  .shortcuts { font-size: 13px; gap: 16px; margin-top: 6px }
  .intro { font-size: 17px; max-width: 32ch }
  .scroll-to { font-size: 12px; gap: 8px; height: 48px }
  .scroll-to span { width: 36px; height: 36px }
}
/* Leave a direct map link beside Festival even on the smallest phones.
   The stamp count takes the place of the long wordmark on narrow screens. */
@media (max-width: 609px) {
  .nav-link[href="#places"] { display: none }
}
@media (max-width: 563px) {
  .masthead { flex-wrap: wrap }
  .masthead :deep(.wordmark) { font-size: clamp(18px,4.7vw,20px); flex-shrink: 0 }
  .masthead :deep(.wordmark img) { width: 1.45em }
  .family { padding-inline: 11px }
  nav { gap: 12px; margin-left: auto }
  nav :deep(button[aria-label^="My stamps"]) { padding-inline: 7px; gap: 4px; font-size: 13px }
  .nav-link :deep(svg) { display: none }
}
@media (max-width: 478px) {
  .masthead:has([aria-label^="My stamps"]) :deep(.wordmark img) { display: none }
}
@media (max-width: 448px) {
  .scroll-to { font-size: 0; gap: 0 }
  .masthead:has([aria-label^="My stamps"]) :deep(.wordmark span) { display: none }
  .masthead:has([aria-label^="My stamps"]) :deep(.wordmark img) { display: block; width: 36px }
}
@media (max-width: 400px) {
  .question input { font-size: 16px; letter-spacing: -.04em }
  .question { gap: 7px; padding-left: 14px }
}
@media (max-width: 365px) {
  .masthead :deep(.wordmark img) { display: none }
  .region { letter-spacing: .16em }
}
@media (max-width: 360px) {
  .question > :deep(svg) { display: none }
  .shortcuts { gap: 10px }
}
@media (max-width: 352px) {
  .family :deep(svg) { display: none }
}
/* Reserve the playback row even when a short viewport also shows the mission switch. */
@media (max-aspect-ratio: 6/5) and (max-height: 780px) {
  .welcome { padding-top: 12svh; padding-bottom: max(80px, calc(var(--bottom) + 60px)) }
  h1 { font-size: min(22vw, 18svh) }
}
@media (max-aspect-ratio: 6/5) and (max-height: 600px) {
  .welcome { padding-top: 7svh }
  .intro { font-size: 16px; line-height: 1.38 }
  .question { margin-top: 16px }
}
@media (min-aspect-ratio: 6/5) and (max-width: 780px) {
  h1 { font-size: 14vw }
  .welcome { padding-top: 32px; padding-bottom: 90px; margin-left: 0 }
  .question { width: max(330px,55vw) }
}

@media (min-aspect-ratio: 6/5) and (max-height: 700px) {
  .guide {
    --edge: max(4.5vw, env(safe-area-inset-left), env(safe-area-inset-right));
    --bottom: max(16px, env(safe-area-inset-bottom));
  }
  .masthead { padding-top: max(14px, env(safe-area-inset-top)) }
  .welcome { padding: 18px 0 78px }
  h1 { font-size: min(13vw, 21svh) }
  .intro { font-size: 17px; max-width: 32ch; line-height: 1.37 }
  .region { font-size: 11px }
  .region svg { width: 25px; height: 25px }
  .question { padding: 5px 5px 5px 17px; margin-top: 17px; gap: 10px; width: clamp(320px, 42vw, 490px) }
  .question button { width: 43px }
  .question input { height: 42px; font-size: 16px }
  .shortcuts { margin: 4px 0 0 3px }
}
@media (min-aspect-ratio: 6/5) and (max-height: 520px) {
  .masthead { padding-top: max(8px, env(safe-area-inset-top)) }
  .masthead :deep(.wordmark) { font-size: 22px }
  .family { padding: 0 14px; min-height: 40px }
  .welcome { padding: 8px 0 10px; margin-left: 0 }
  .welcome:has(.location-error) { padding-bottom: calc(var(--bottom) + 54px) }
  .region { display: none }
  h1 { font-size: min(12vw, 20svh) }
  .intro { font-size: 15px; max-width: min(37ch, 51vw) }
  .question { margin-top: 12px }
  .shortcuts { font-size: 13px; gap: 16px }
  .scroll-to { font-size: 0; gap: 0; right: calc(var(--edge) + 234px); height: 46px }
  .scroll-to span { width: 38px; height: 38px }
}
@media (max-width: 630px) and (min-aspect-ratio: 6/5) and (max-height: 520px) {
  .question { width: min(60vw, 320px) }
  .question > :deep(svg) { display: none }
  .shortcuts { font-size: 12px; gap: 10px }
  .scroll-to { display: none }
}

/* On narrow landscape screens the playback buttons share the shortcuts' horizontal space. */
@media (max-width: 550px) and (min-aspect-ratio: 6/5) and (max-height: 520px) {
  .welcome { padding-bottom: calc(var(--bottom) + 54px) }
}

@media (prefers-reduced-motion: no-preference) {
  :global(html:has(.guide:not(.still))) { scroll-behavior: smooth }
  /* Mask the rising letters at the baseline, leaving space for the flight overhead. */
  h1 { clip-path: inset(-200% -50% 0); padding: 0 .11em .04em .03em; margin-left: -.065em; margin-bottom: .07em }
  h1 span {
    display: inline-block;
    transform-origin: 0 100%;
    animation: title-in 1.1s var(--ease-out-expo) calc(60ms + var(--i) * 47ms) backwards;
  }
  .masthead, .region, .intro, .question, .shortcuts, .scroll-to {
    animation: rise .9s var(--ease-out-expo) backwards;
  }
  .region svg { animation: turn 1.8s var(--ease-out-expo) backwards }
  .region::after { animation: trail 1s .3s var(--ease-out-expo) backwards; transform-origin: left }
  .intro { animation-delay: .32s }
  .question { animation-delay: .42s }
  .shortcuts { animation-delay: .52s }
  .scroll-to { animation-delay: .65s }
  .scroll-to :deep(svg) { animation: point 1.5s .8s 2 ease-in-out }
  .question button { overflow: hidden }
  .question button:hover :deep(svg) { animation: send .45s var(--ease-out-quart) }
  .question:focus-within > :deep(svg) { animation: turn 1s var(--ease-out-expo) }
}
@keyframes title-in {
  from { opacity: 0; transform: translateY(95%) rotate(9deg) }
  45% { opacity: 1 }
}
@keyframes trail { from { transform: scaleX(0) } }
@keyframes turn { from { transform: rotate(-130deg) scale(.5) } }
@keyframes point { 50% { transform: translateY(4px) } }
@keyframes send {
  49% { transform: translateX(40px) }
  50% { transform: translateX(-40px) }
}

#places { margin: auto; padding: clamp(56px, 7vw, 130px) var(--edge) 32px; text-align: center; max-width: 1780px }
#places h2 { font: 500 clamp(54px, 6vw, 108px)/1 var(--serif); letter-spacing: -.05em }
#places i { color: #985328 }
#places p { margin: 14px auto 0; color: #445563; text-wrap: balance }
.windows { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3vw; margin-block: clamp(42px,5vw,90px) }
.windows button { display: block; width: 100%; color: #455566; line-height: 1.4; font-size: 15px; text-wrap: balance }
.windows strong { display: block; font: 600 clamp(25px,2.1vw,38px)/1.05 var(--serif); color: var(--ink-blue); margin: 24px auto 9px; letter-spacing: -.038em }
.arch {
  position: relative; display: block; width: 100%; aspect-ratio: .86; border-radius: 50% 50% 3px 3px / 43% 43% 3px 3px;
  overflow: hidden; outline: 1px solid #bc976e99; outline-offset: 6px;
  background: #23465d url('/camerino.svg') no-repeat center / 26% auto;
}
.arch img {
  width: 100%; height: 100%; object-fit: cover; opacity: 0;
  transition: transform 1.15s var(--ease-out-expo), opacity .32s;
}
.arch img.shown { opacity: 1 }
.arch::before { content: ''; position: absolute; inset: 0; z-index: 1; background: linear-gradient(0deg,#06152280, transparent 40%) }
.index, .open { position: absolute; z-index: 1; bottom: 14px }
.index { left: 18px; font: italic 500 34px/1 var(--serif); color: var(--ivory) }
.open {
  display: grid; place-items: center; right: 14px; height: 44px; width: 44px; border-radius: 50%;
  color: var(--ink-blue); background: var(--ivory); transition: transform .6s var(--ease-out-expo), background .4s;
}
.windows button:is(:hover, :focus-visible) img { transform: scale(1.09) }
.windows button:is(:hover, :focus-visible) .open { transform: rotate(45deg); background: var(--gold) }
footer { border-top: 1px solid #bfaf91; padding-top: 24px; text-align: left; display: flex; align-items: center; justify-content: space-between; gap: 20px }
#places footer p { margin: 4px 0; font-size: 13px; text-wrap: pretty }
footer p a { text-decoration: underline }
footer > a { display: grid; place-items: center; width: 48px; height: 48px; border: 1px solid #bfaf91; border-radius: 50%; flex: none }
footer > a:hover { background: var(--gold) }
@media (max-width: 980px) {
  .windows { grid-template-columns: 1fr 1fr; gap: 36px 6vw }
}
@media (max-width: 680px) {
  #places { padding-inline: 6.5vw }
  #places p { font-size: 15px }
  .windows strong { font-size: 23px; margin: 16px auto 6px }
  .windows button { font-size: 13px }
  .arch { outline-offset: 3px }
  .index, .open { bottom: 8px }
  .index { left: 9px; font-size: 25px }
  .open { right: 8px; width: 32px; height: 32px }
  .open :deep(svg) { width: 19px }
}
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) {
    .guide:not(.still) .windows li {
      animation: arch-in linear both; animation-timeline: view(); animation-range: entry 0% entry 55%;
    }
    .guide:not(.still) .windows li:nth-child(even) { animation-range: entry 0% entry 75% }
    @keyframes arch-in { from { transform: translateY(34px) scale(.964) } }
  }
}
</style>
