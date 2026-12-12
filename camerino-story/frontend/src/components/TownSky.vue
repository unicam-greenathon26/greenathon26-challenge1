<script setup lang="ts">
import '../papilio-path.css'
import { ref, onBeforeUnmount, onMounted } from 'vue'
import { useApproach } from '../useApproach'
import { useSkyMotion } from '../useSkyMotion'
import { useVista } from '../useVista'
import { useSoundscape } from '../soundscape'
import { skies, selected, paused } from '../landscape'
import HillsideAir from './HillsideAir.vue'
import HillsideLights from './HillsideLights.vue'
import Icon from './Icon.vue'

const { wanted, pending, previous, failed, choose, loaded, unavailable } = useVista()
const visible = ref(false)
const { clouds, swifts, butterfly, moving } = useSkyMotion(visible)
const { enabled, loading } = useSoundscape(
  () => pending.value < 0 ? skies[selected.value]!.id : undefined, visible,
)
const stage = ref<HTMLElement>()
const nearby = useApproach(stage, 320)
// Scrolling to #places can leave a fraction of a CSS pixel at the fold.
// Treat that as out of view for both the soundscape and the moving details.
const threshold = .01
const observer = new IntersectionObserver(([entry]) => {
  visible.value = (entry?.intersectionRatio ?? 0) >= threshold
}, { threshold })
onMounted(() => { if (stage.value) observer.observe(stage.value) })
onBeforeUnmount(() => observer.disconnect())

// Position in the flock, width in pixels and offset in the eight-second film.
const birds = [
  [0, 0, 30, 2.45], [3.4, -2, 22, .58], [6.8, .75, 38, 6.74],
  [9, -3.4, 20, 3.91], [11.6, -.45, 28, 1.37], [15.5, -2.3, 18, 5.32],
] as const
</script>

<template>
  <div ref="stage" class="panorama" :class="[skies[selected]?.id, { paused, offscreen: !visible }]" aria-hidden="true">
    <div class="landscape">
      <template v-for="(sky, i) of skies" :key="sky.id">
        <img v-if="nearby && wanted.has(i)" :src="'/panorama/' + sky.id + '.webp'" alt="" fetchpriority="high"
          :class="{ lit: i === selected, previous: i === previous }"
          @load="loaded($event, i)" @error="unavailable(i)" />
      </template>
      <HillsideLights class="sky-pass" />
      <HillsideAir v-if="clouds" class="sky-pass" :class="{ moving }" />
    </div>
    <div v-if="swifts" class="flocks" :class="{ moving }">
      <div v-for="group of 2" :key="group" class="flock">
        <i v-for="([x, y, w, phase], i) of birds" :key="i" class="swift"
          :style="{ left: x + 'vmax', top: y + 'vmax', width: w + 'px', '--phase': -phase + 's' }"></i>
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
  <Teleport v-if="butterfly" to="#town > span:last-child">
    <i class="perch" aria-hidden="true">
      <i class="swallowtail" :class="{ moving, morning: skies[selected]?.id === 'day' }"></i>
    </i>
  </Teleport>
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
    <p v-if="failed >= 0" role="status">{{ skies[failed]?.name }} couldn’t load. Tap to retry.</p>
    <div class="times" :style="{ '--current': selected }">
      <button v-for="(sky, i) of skies" :key="sky.id" type="button" :aria-label="sky.name"
        :aria-pressed="selected === i" :aria-busy="pending === i" :title="sky.name" @click="choose(i)">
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
}
/* The previous frame stays opaque below the dissolve. */
.landscape .previous { opacity: 1 }
.landscape .lit { opacity: 1; z-index: 1; transition: opacity 1.1s cubic-bezier(.4,0,.25,1) }
.sky-pass {
  position: absolute; z-index: 2; overflow: hidden;
  /* Match object-fit cover and object-position at every crop. */
  width: max(100cqw, calc(100cqh * 1672 / 941)); max-width: none; height: auto; aspect-ratio: 1672 / 941;
  left: var(--vista-x); top: var(--vista-y);
  transform: translate(calc(-1 * var(--vista-x)), calc(-1 * var(--vista-y)));
}
@supports not (width: 1cqw) { .sky-pass { display: none } }
@media (prefers-reduced-motion: reduce) { .sky-pass { display: none } }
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
.daylight p {
  position: absolute; bottom: calc(100% + 10px); right: 0; width: max-content;
  max-width: 77vw; padding: 8px 12px; border-radius: 12px; background: #102a3c; font-size: 13px;
}
.times button[aria-busy=true]::after {
  content: ''; position: absolute; inset: 3px; border: 2px solid currentColor; border-top-color: transparent; border-radius: 50%;
}
@media (prefers-reduced-motion: no-preference) {
  .times button[aria-busy=true]::after { animation: waiting .9s linear infinite }
}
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
  position: absolute; top: 24%; left: 0;
  animation: over-hills 26s linear infinite -5.8s;
}
.flock:nth-child(2) { animation-delay: -18.8s; top: 21%; scale: .68 }
/* Anchor a zero-width box on the letter's baseline. The round top of
   Cormorant's o rises 13 units above its 386-unit x-height. */
.perch { display: inline-block; vertical-align: baseline; position: relative; width: 0; height: 0 }
.swallowtail {
  position: absolute; pointer-events: none; left: -.184em; top: -1.034ex;
  width: min(.5em, 104px); aspect-ratio: 1;
  translate: -50% -57.7%;
  background: url('/panorama/papilio.avif') no-repeat 0 0 / 1600% 1200%;
  animation: column calc(8s / 12) steps(16) infinite, row 8s steps(12) infinite,
    swallowtail-flight 8s linear infinite;
  opacity: 0; transition: opacity .55s;
  filter: drop-shadow(0 1px 2px rgb(22 25 36 / .24));
}
.swallowtail.morning { opacity: 1 }
/* Narrow the horizontal circuit above the type on compact screens. */
@media (max-width: 590px) and (max-aspect-ratio: 6/5) {
  .swallowtail { --arc: .63 }
}
@media (max-width: 436px) and (max-aspect-ratio: 6/5) {
  .swallowtail { --arc: .39 }
}
.swallowtail:not(.moving), .swallowtail:not(.morning) { animation-play-state: paused }
.swift {
  position: absolute; aspect-ratio: 1;
  background: url('/panorama/swift.webp') no-repeat 0 0 / 1600% 1200%;
  animation: column calc(8s / 12) steps(16) infinite, row 8s steps(12) infinite,
    thermal 3.7s ease-in-out infinite alternate;
  animation-delay: var(--phase);
}
/* 16 × 12 Cycles frames. A background position spans one tile less than
   the full sheet. Stop on the last tile, then wrap to the next row. */
@keyframes column { to { background-position-x: calc(1600% / 15) } }
@keyframes row { to { background-position-y: calc(1200% / 11) } }
@keyframes thermal {
  from { transform: translate(-.5vmax, -.85vmax) }
  to { transform: translate(.55vmax, .7vmax) }
}
@keyframes over-hills {
  0% { transform: translate(102vw, -8vh) scale(.5); opacity: 0 }
  13% { transform: translate(78vw, 0) scale(.81); opacity: .76 }
  28% { transform: translate(54vw, 1vh) rotate(-8deg) scale(1); opacity: .94 }
  46% { transform: translate(23vw, -9vh) rotate(12deg) scale(.67); opacity: .41 }
  64%, 100% { transform: translate(-8vw, -7vh) scale(.5); opacity: 0 }
}
@media (max-width: 700px) {
  .flock { scale: .76; top: 22% }
  .flock:nth-child(2) { scale: .52 }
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
.flocks:not(.moving) *, .night .flock, .night .swift, .day .lights i { animation-play-state: paused }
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
  .motion, .flocks, .lights, .falling-star, .swallowtail { display: none }
  .panorama, .landscape { animation: none !important }
}
</style>
