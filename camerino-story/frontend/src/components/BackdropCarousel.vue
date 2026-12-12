<script setup lang="ts">
import { backdrop } from '../landscape'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Image } from '../types'
import { domain } from '../ui'
import Icon from './Icon.vue'

const props = defineProps<{ images: Image[] }>()
const failed = ref(new Set<string>())
const shown = computed(() => props.images.filter((i) => !failed.value.has(i.url)))
const index = ref(0)
const current = computed(() => shown.value[index.value % Math.max(shown.value.length, 1)])
const multiple = computed(() => shown.value.length > 1)
const stage = ref<HTMLElement>()
const visible = ref(false)
const paused = ref(matchMedia('(prefers-reduced-motion: reduce)').matches)
const running = computed(() => visible.value && multiple.value && !paused.value)
const observer = new IntersectionObserver(([entry]) => { visible.value = !!entry?.isIntersecting })
let timer: ReturnType<typeof setInterval> | undefined

function step(delta: number) {
  index.value = (index.value + delta + shown.value.length) % shown.value.length
}
function browse(delta: number) {
  paused.value = true
  step(delta)
}

onMounted(() => { if (stage.value) observer.observe(stage.value) })
watch(running, (play) => {
  clearInterval(timer)
  if (play) timer = setInterval(() => step(1), 7500)
})
onBeforeUnmount(() => {
  observer.disconnect()
  clearInterval(timer)
})
</script>

<template>
  <div ref="stage" class="photo-stage">
    <img v-if="!shown.length" :src="backdrop" alt="" class="on" />
    <img
      v-for="img in shown" :key="img.url" :src="img.url"
      :alt="img === current ? img.alt : ''" :class="{ on: img === current }"
      @error="failed.add(img.url)"
    />
    <div class="curtain"></div>
    <div class="photo-tools">
      <div v-if="multiple" class="controls" role="group" aria-label="Story photographs">
        <button type="button" aria-label="Previous photo" @click="browse(-1)">
          <Icon name="chevron-left" :size="17" />
        </button>
        <span>{{ (index % shown.length) + 1 }} / {{ shown.length }}</span>
        <button type="button" aria-label="Next photo" @click="browse(1)">
          <Icon class="rotate-180" name="chevron-left" :size="17" />
        </button>
        <button type="button" :aria-label="paused ? 'Play slideshow' : 'Pause slideshow'" @click="paused = !paused">
          <Icon :name="paused ? 'play' : 'pause'" :size="15" />
        </button>
      </div>
      <a v-if="current?.source_page_url" class="credit" :href="current.source_page_url" target="_blank" rel="noopener">
        <span>Photo by {{ current.credit || domain(current.source_page_url) }}</span>
        <Icon name="arrow-ne" :size="14" />
      </a>
      <span v-else-if="current?.credit" class="credit">Photo by {{ current.credit }}</span>
      <span v-else-if="!current" class="credit">Illustrated panorama</span>
    </div>
  </div>
</template>

<style scoped>
.photo-stage, img, .curtain { position: absolute; inset: 0; width: 100%; height: 100% }
.photo-stage { overflow: hidden; background: #102a3c; color: #fffbf1 }
img { object-fit: cover; opacity: 0; transform: scale(1.09); transition: opacity 1s, transform 1.9s var(--ease-out-expo) }
img.on { opacity: 1; transform: scale(1) }
.curtain { background: linear-gradient(180deg,#041832a1,transparent 28%,#051b2e3b 42%,#041b30ce 76%,#04182be8) }
.photo-tools {
  position: absolute; bottom: var(--book-pad, 30px); inset-inline: var(--book-pad, 30px);
  display: flex; gap: 18px; align-items: center; justify-content: space-between;
}
.controls, .credit { display: flex; align-items: center; border-radius: 30px; font-size: 13px; font-weight: 500 }
.controls { flex: none; background: #10253573; border: 1px solid #fff7; overflow: hidden }
.controls span { font-variant-numeric: tabular-nums }
.controls button { display: grid; place-items: center; width: 42px; height: 42px; border-radius: 50% }
.controls button:hover { background: #fff3 }
.controls button:focus-visible { outline-offset: -4px }
.credit { min-width: 0; gap: 4px; min-height: 42px; color: #fffdf0dd }
a.credit span { text-overflow: ellipsis; white-space: nowrap; overflow: hidden }
a.credit:hover { text-decoration: underline }
a.credit svg { flex: none }
@media (max-width: 480px) {
  .photo-tools { gap: 8px; bottom: 13px }
  .controls button { width: 37px; height: 39px }
  .credit { font-size: 12px }
}
</style>
