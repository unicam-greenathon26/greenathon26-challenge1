<script setup lang="ts">
import { computed, useTemplateRef } from 'vue'
import { useBookFilm } from '../useBookFilm'
import Icon from './Icon.vue'

const film = useTemplateRef<HTMLVideoElement>('film')
const { nearby, poster, available, revealed, playing, finished, progress,
  toggle, started, completed, updateTime, waiting, failed } = useBookFilm(film)
const label = computed(() => (playing.value ? 'Pause' : finished.value ? 'Replay' : 'Play') + ' pop-up book')
</script>

<template>
  <div class="book">
    <img v-if="nearby" :src="poster" alt="Pip the owl with a pop-up book of Camerino." width="1280" height="768">
    <video ref="film" aria-hidden="true" muted playsinline preload="none" :class="{ revealed }"
      @playing="started" @ended="completed" @timeupdate="updateTime" @waiting="waiting" @error="failed" />
    <button v-if="available" type="button" :aria-label="label" :title="label" @click="toggle">
      <Icon :name="playing ? 'pause' : finished ? 'replay' : 'play'" :size="18" />
      <svg viewBox="0 0 46 46" aria-hidden="true">
        <circle cx="23" cy="23" r="22" pathLength="1" stroke-dasharray="1" :stroke-dashoffset="1-progress" />
      </svg>
    </button>
  </div>
</template>

<style scoped>
.book { position: relative; aspect-ratio: 5 / 3; background: #0a283c }
img, video {
  position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
  object-position: 54% 50%; pointer-events: none;
}
video { opacity: 0 }
.revealed { opacity: 1 }
.book::after {
  content: ''; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, var(--dusk), #0c273acc 7%, transparent 23%);
}
button {
  position: absolute; z-index: 1; bottom: clamp(14px, 1.7vw, 29px); right: clamp(14px, 1.7vw, 29px);
  display: grid; place-items: center; width: 46px; height: 46px; border-radius: 50%;
  color: var(--ivory); background: #081c2cc2; box-shadow: inset 0 0 0 1px #fffaf080;
}
button:hover { background: var(--ink-blue) }
button > svg:last-child {
  position: absolute; inset: 0; width: 100%; height: 100%; transform: rotate(-90deg);
  fill: none; stroke: var(--gold); stroke-width: 2;
}
@media (prefers-reduced-motion: no-preference) {
  .revealed { transition: opacity .16s }
  .revealed + button circle { transition: stroke-dashoffset .26s linear }
}
@media (max-width: 900px) {
  .book::after { background: linear-gradient(0deg, var(--dusk), transparent 16%) }
  button { inset: clamp(8px, 3vw, 22px) auto auto clamp(8px, 3vw, 22px) }
}
</style>
