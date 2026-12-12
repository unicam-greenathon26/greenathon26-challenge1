<script setup lang="ts">
import { ref, onBeforeUnmount, onMounted } from 'vue'
import { useSoundscape } from '../soundscape'
import { skies, selected, paused } from '../landscape'
import HillsideLights from './HillsideLights.vue'
import Icon from './Icon.vue'

const visible = ref(true)
const { enabled, loading } = useSoundscape(() => skies[selected.value]!.id, visible)
const stage = ref<HTMLElement>()
// Scrolling to #places can leave a fraction of a CSS pixel at the fold.
// Treat that as out of view for both the soundscape and the moving details.
const threshold = .01
const observer = new IntersectionObserver(([entry]) => {
  visible.value = (entry?.intersectionRatio ?? 0) >= threshold
}, { threshold })
onMounted(() => { if (stage.value) observer.observe(stage.value) })
onBeforeUnmount(() => observer.disconnect())

// Vary the size, phase and formation of the swifts in the two flocks.
const birds = [[0, 0, 17], [3, -1.6, 14], [6.8, .75, 22], [8, -3, 13], [11, -.45, 16], [15.5, -2.3, 10]]
</script>

<template>
  <div ref="stage" class="panorama" :class="[skies[selected]?.id, { paused, offscreen: !visible }]" aria-hidden="true">
    <div class="landscape">
      <img
        v-for="(sky, i) of skies" :key="sky.id"
        :src="'/panorama/' + sky.id + '.webp'" alt="" :fetchpriority="i === 1 ? 'high' : 'low'"
        :class="{ lit: i === selected }"
      />
      <HillsideLights />
    </div>
    <div class="flocks">
      <div v-for="group of 2" :key="group" class="flock">
        <svg v-for="([x, y, w], i) of birds" :key="i" viewBox="0 0 42 21"
          :style="{ left: x + 'vmax', top: y + 'vmax', width: w + 'px', '--bird': i }">
          <path d="M1 3Q13 3 21 13Q28 0 41 1Q29 5 24 16L26 20L20 17L16 20L18 15Q13 8 1 3Z"/>
        </svg>
      </div>
    </div>
    <div class="falling-star"></div>
    <div class="shade"></div>
    <div class="lights">
      <i v-for="n of 38" :key="n" :style="{
        left: (n * 31.7 % 100) + '%', bottom: ((n ** 2 * 3.8) % 31) + '%',
        animationDuration: (6 + n % 8) + 's', animationDelay: -(n * 3.57) + 's',
        '--drift': (n % 2 ? 1 : -1) * (n % 5 + 2) + 'vw',
      }"></i>
    </div>
  </div>
  <div class="playback" role="group" aria-label="Landscape playback">
    <button type="button" class="motion" :aria-label="paused ? 'Play landscape animation' : 'Pause landscape animation'"
      :title="paused ? 'Play animation' : 'Pause animation'" @click="paused = !paused">
      <Icon :name="paused ? 'play' : 'pause'" :size="16" />
    </button>
    <button type="button" class="sound" :aria-pressed="enabled" :aria-busy="loading"
      :aria-label="enabled ? 'Mute soundscape' : 'Play soundscape'"
      :title="enabled ? 'Mute soundscape' : 'Play soundscape'" @click="enabled = !enabled">
      <Icon :name="enabled ? 'speaker' : 'muted'" :size="19" />
    </button>
  </div>
  <div class="daylight" role="group" aria-label="Change the time of day">
    <span aria-live="polite"><span :key="selected">{{ skies[selected]?.name }}</span></span>
    <div class="times" :style="{ '--current': selected }">
      <button v-for="(sky, i) of skies" :key="sky.id" type="button" :aria-label="sky.name"
        :aria-pressed="selected === i" :title="sky.name" @click="selected = i">
        <Icon :name="sky.icon" :size="21" :stroke="1.65" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.panorama, .landscape, .shade, .landscape img { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none }
.panorama { --vista-x: 76%; --vista-y: 21%; container-type: size; z-index: -1; overflow: hidden; background: #112e47 }
.landscape img {
  object-fit: cover;
  object-position: var(--vista-x) var(--vista-y);
  opacity: 0;
  transition: opacity 1.5s cubic-bezier(.4,0,.25,1);
}
.landscape .lit { opacity: 1; z-index: 1; transition-duration: 1.1s }
.shade {
  z-index: 2;
  background:
    linear-gradient(90deg, rgb(5 26 48 / .61), rgb(6 25 44 / .35) 39%, transparent 65%),
    linear-gradient(0deg, rgb(5 18 31 / .78), transparent 25%, transparent 75%, rgb(6 23 43 / .58));
}
.day .shade { background-color: #071d3624 }
.daylight { display: flex; align-items: center; gap: 18px; position: absolute; bottom: var(--bottom); right: var(--edge) }
.daylight > span { font-size: 13px; font-weight: 500; text-shadow: 0 1px 5px #142135 }
.daylight > span span { display: block; animation: appear .5s var(--ease-out-expo) }
.times {
  --side: 44px;
  position: relative; display: flex; padding: 4px; background: #0c202a66; backdrop-filter: blur(15px);
  border: 1px solid #fff6; border-radius: 100px;
}
.times::before {
  content: ''; position: absolute; top: 4px; left: 4px; width: var(--side); height: var(--side);
  background: var(--gold); border-radius: 50%; transform: translateX(calc(var(--current) * 100%));
  transition: transform .6s var(--ease-out-expo);
}
.times button { position: relative; width: var(--side); height: var(--side); display: grid; place-items: center; border-radius: 50%; transition: color .35s }
.times button[aria-pressed=true] { color: #172433 }
.times :deep(svg) { transition: transform .45s var(--ease-out-expo) }
.times button:hover :deep(svg) { transform: scale(1.13) rotate(12deg) }
@keyframes appear { from { transform: translateY(6px); opacity: 0 } }
@media (max-aspect-ratio: 6/5) {
  .panorama { --vista-x: 85%; --vista-y: 34% }
  .shade { background: linear-gradient(180deg,#071d36aa, transparent 26%, #071b31c9 62%, #071729be 100%) }
}
@media (max-aspect-ratio: 6/5) and (max-height: 780px) {
  .shade { background: linear-gradient(180deg, #071d36aa, transparent 20%, #071b31c9 52%, #071729be 100%) }
}
@media (max-width: 700px) {
  .daylight > span { display: none }
  .times { --side: 40px; padding: 3px }
  .times::before { inset: 3px auto auto 3px }
}

.playback {
  position: absolute; bottom: calc(var(--bottom) + 6px); left: 50%; transform: translateX(-50%);
  display: flex; gap: 10px;
}
.playback button {
  display: grid; place-items: center; border: 1px solid #fff6; border-radius: 50%; width: 42px; height: 42px;
  transition: background .3s;
}
.playback button:hover { background: #ffffff30 }
.sound[aria-pressed=true] { border-color: var(--gold); color: var(--gold); background: #101f3280 }
@media (prefers-reduced-motion: no-preference) {
  .sound[aria-busy=true] :deep(svg) { animation: waiting .6s ease infinite alternate }
  @keyframes waiting { to { opacity: .4 } }
}
.landscape { transform-origin: 70% 40%; animation: approach 18s ease-in-out infinite alternate }
@keyframes approach {
  from { transform: scale(1.002) }
  to { transform: scale(1.055) }
}
.flocks, .lights { position: absolute; inset: 0; z-index: 3; transition: opacity 1s }
.night .flocks, .day .lights { opacity: 0 }
.flock {
  position: absolute; top: 26%; left: 0;
  animation: over-hills 36s linear infinite -11s;
}
.flock:nth-child(2) { animation-delay: -29s; top: 22%; scale: .68 }
.flock svg {
  position: absolute; fill: #102032;
  animation: wings 2.45s ease-in-out infinite;
  animation-delay: calc(var(--bird) * -.23s); transform-origin: 50% 70%;
}
@keyframes wings {
  0%, 38%, 75%, 100% { transform: rotate(12deg) scaleY(.78) }
  8%, 22% { transform: rotate(3deg) scaleY(-.46) }
  15%, 29% { transform: rotate(-4deg) scaleY(1.05) }
  56% { transform: rotate(-8deg) scaleY(.56) }
}
@keyframes over-hills {
  0% { transform: translate(92vw, -9vh) scale(.5); opacity: 0 }
  12% { transform: translate(75vw, 1vh) scale(.85); opacity: .9 }
  29% { transform: translate(55vw, 2vh) rotate(-8deg) }
  48% { transform: translate(32vw, -10vh) rotate(12deg) scale(.65); opacity: .3 }
  70%, 100% { transform: translate(5vw, -8vh) scale(.5); opacity: 0 }
}
.falling-star {
  position: absolute; top: 8%; left: 60%; opacity: 0; width: 112px; height: 2px; z-index: 2;
  background: linear-gradient(90deg,#fffc,transparent); border-radius: 100%; rotate: -25deg;
}
.night .falling-star { animation: star 9s 1.1s linear infinite }
@keyframes star {
  0% { transform: translateX(0) scaleX(.05) }
  2% { opacity: 1 }
  6% { transform: translateX(-16vw); opacity: .8 }
  10%,100% { transform: translateX(-27vw) scaleX(.05); opacity: 0 }
}
.lights i {
  position: absolute; border-radius: 50%; width: 3px; height: 3px;
  background: #ffeda3; box-shadow: 0 0 5px 1px #ffce5c, 0 0 13px 3px #f3922680;
  animation: float-up ease-in-out infinite;
}
.lights i:nth-child(3n) { width: 2px; height: 2px }
@keyframes float-up {
  0%, 100% { transform: scale(.2); opacity: 0 }
  28% { transform: translate(1vw,-4vh); opacity: .88 }
  45% { opacity: .08 }
  56% { transform: translate(var(--drift),-10vh) scale(.8); opacity: .8 }
  85% { transform: translate(0,-14vh) scale(.3); opacity: 0 }
}
@supports (animation-timeline: scroll()) {
  .panorama:not(.paused) { animation: horizon linear both; animation-timeline: scroll(); animation-range: 0 100vh }
  @keyframes horizon { to { transform: translateY(28%) scale(1.12) } }
}
.panorama:is(.paused, .offscreen) * { animation-play-state: paused }
.night .flock, .night .flock svg, .day .lights i { animation-play-state: paused }
@media (max-width: 700px) {
  .daylight { gap: 6px }
  .playback button { height: 36px; width: 36px }
}
@media (max-width: 448px) {
  .playback { left: calc(var(--edge) + 46px); transform: none }
}
@media (max-width: 372px) {
  .times { --side: 34px }
  .daylight { bottom: calc(var(--bottom) + 3px) }
}
@media (min-aspect-ratio: 6/5) and (max-height: 520px) {
  .daylight > span { display: none }
  .times { --side: 38px; padding: 3px }
  .times::before { inset: 3px auto auto 3px }
  .playback button { width: 38px; height: 38px }
  .playback { left: auto; right: calc(var(--edge) + 138px); transform: none; bottom: calc(var(--bottom) + 4px) }
}
@media (prefers-reduced-motion: reduce) {
  .motion, .flocks, .lights, .falling-star { display: none }
  .panorama, .landscape { animation: none !important }
}
</style>
