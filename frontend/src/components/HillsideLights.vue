<script setup lang="ts">
// Coordinates are on the shared 1672 × 941 painting, in a view 880 units wide.
// Vary their rhythm so that neighbouring rooms don't all light up together.
const windows = [
  [557.2, 310.5, 3.2, 8], [567.8, 329, 2.8, 8], [641.8, 293.4, 3.1, 8],
  [676, 291.8, 3.2, 8.6], [701.9, 290.7, 3.4, 8.2], [718, 291, 3, 7.9],
  [773.3, 265.4, 3.8, 8], [787.1, 265.2, 4, 7.8], [719.3, 246, 2.5, 6.5],
  [695, 231.5, 2.8, 6], [518.9, 306.4, 2, 5], [516.2, 257, 2.2, 5],
] as const
const lamps = [[448,341], [490,345], [528,345], [591,311], [603,278], [652,315],
  [703,314], [773,304], [812,300], [842,229], [717,125], [780,112]]
const stars = [[298,50], [418,52], [496,84], [680,20], [833,54], [639,42], [176,76], [53,129]]
</script>

<template>
  <svg class="hillside" viewBox="0 0 880 495.263" focusable="false">
    <defs>
      <radialGradient id="lantern-halo">
        <stop stop-color="#fff5a8" />
        <stop offset=".23" stop-color="#ffce55" stop-opacity=".55" />
        <stop offset="1" stop-color="#ff9d24" stop-opacity="0" />
      </radialGradient>
      <radialGradient id="star-glow">
        <stop stop-color="white" />
        <stop offset="1" stop-color="#99e2ff" stop-opacity="0" />
      </radialGradient>
    </defs>
    <g class="sun-haze">
      <circle cx="584" cy="159" r="77" fill="url(#lantern-halo)" />
    </g>
    <g class="windows">
      <g v-for="([x,y,w,h], i) in windows" :key="i"
        :style="{ animationDuration: (14 + i % 4 * 3) + 's', animationDelay: -(i * 7.17) + 's' }">
        <circle :cx="x" :cy="y" r="12" fill="url(#lantern-halo)" />
        <rect :x="x - w / 2" :y="y - h / 2" :width="w" :height="h" fill="#ffe48b" rx=".38" />
      </g>
    </g>
    <g class="nightfall">
      <circle v-for="([x,y], i) in lamps" :key="'lamp-' + i"
        :cx="x" :cy="y" :r="i % 3 + 10" fill="url(#lantern-halo)"
        :style="{ animationDuration: (3 + i % 5) + 's', animationDelay: -(i * 2.6) + 's' }" />
      <g v-for="([x,y], i) in stars" :key="'star-' + i" :transform="'translate(' + x + ' ' + y + ')'">
        <g class="glint" :style="{ animationDelay: -(i * 3.56) + 's' }">
          <circle r="4.3" fill="url(#star-glow)" />
          <path fill="#f3faff" d="M0 -7 .47 -.54 5 0 .47 .54 0 7 -.47 .54 -5 0 -.47 -.54Z" />
        </g>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.hillside {
  position: absolute; z-index: 2; overflow: hidden;
  /* Match object-fit cover and object-position at every crop. */
  width: max(100cqw, calc(100cqh * 1672 / 941)); max-width: none; height: auto;
  left: var(--vista-x); top: var(--vista-y);
  transform: translate(calc(-1 * var(--vista-x)), calc(-1 * var(--vista-y)));
  mix-blend-mode: screen;
}
.sun-haze, .windows, .nightfall { transition: opacity 1.12s ease; opacity: 0 }
.sunset .windows { opacity: .73 }
.sunset .sun-haze, .night .nightfall { opacity: 1 }
.sunset:not(.paused, .offscreen) .hillside { --dusk: running }
.night:not(.paused, .offscreen) .hillside { --starlight: running }
.sun-haze circle { animation: warmth 10s ease-in-out infinite alternate var(--dusk, paused) }
@keyframes warmth { from { opacity: .16 } to { opacity: .56 } }
.windows g { animation: room linear infinite var(--dusk, paused) }
@keyframes room {
  0%, 27%, 66%, 100% { opacity: 0 }
  31%, 55%, 62% { opacity: .86 }
  45%, 58% { opacity: .59 }
}
.nightfall > circle { animation: wick ease infinite alternate var(--starlight, paused) }
@keyframes wick { 0%, 74% { opacity: .17 } 36%, 100% { opacity: .72 } }
.glint { animation: shine 8.3s ease-in-out infinite var(--starlight, paused); transform-box: fill-box; transform-origin: center }
@keyframes shine {
  0%, 39%, 53%, 100% { opacity: 0; transform: scale(.2) }
  46% { opacity: .86; transform: scale(1) }
}
@supports not (width: 1cqw) { .hillside { display: none } }
@media (prefers-reduced-motion: reduce) { .hillside { display: none } }
</style>
