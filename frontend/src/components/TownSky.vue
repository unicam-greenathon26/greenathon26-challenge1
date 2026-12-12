<script setup lang="ts">
import { ref } from 'vue'
import Icon from './Icon.vue'

const skies = [
  { id: 'day', name: 'Morning', icon: 'sun' },
  { id: 'sunset', name: 'Sunset', icon: 'sunset' },
  { id: 'night', name: 'Night', icon: 'moon' },
]
const selected = ref(1)
</script>

<template>
  <div class="panorama" :class="skies[selected]?.id" aria-hidden="true">
    <div class="landscape">
      <img
        v-for="(sky, i) of skies" :key="sky.id"
        :src="'/panorama/' + sky.id + '.webp'" alt="" :fetchpriority="i === 1 ? 'high' : 'low'"
        :class="{ lit: i === selected }"
      />
    </div>
    <div class="shade"></div>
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
.panorama { z-index: -1; overflow: hidden; background: #112e47 }
.landscape img {
  object-fit: cover;
  object-position: 76% 21%;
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
  .landscape img { object-position: 85% 34% }
  .shade { background: linear-gradient(180deg,#071d36aa, transparent 26%, #071b31c9 62%, #071729be 100%) }
}
@media (max-width: 700px) {
  .daylight > span { display: none }
  .times { --side: 40px; padding: 3px }
  .times::before { inset: 3px auto auto 3px }
}
</style>
