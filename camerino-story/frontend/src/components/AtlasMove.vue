<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from './Icon.vue'

defineProps<{ src: string }>()
const emit = defineEmits<{ finish: [], skip: [] }>()
const film = ref<HTMLVideoElement>()
const playing = ref(false)
let live = true
let timeout: ReturnType<typeof setTimeout>

// A blocked play(), slow connection or interrupted download should leave
// the high-resolution still and question ready to use.
function limit(ms: number) {
  clearTimeout(timeout)
  timeout = setTimeout(finish, ms)
}
function started() {
  playing.value = true
  limit(5500)
}
function finish() {
  if (live) emit('finish')
}
function hidden() {
  if (document.hidden) finish()
}

onMounted(() => {
  document.addEventListener('visibilitychange', hidden)
  limit(2200)
  film.value?.play().catch(finish)
})

onBeforeUnmount(() => {
  live = false
  clearTimeout(timeout)
  document.removeEventListener('visibilitychange', hidden)
  // Stop fetching the old clip even when leaving mid-descent.
  const video = film.value
  if (video) {
    video.pause()
    video.removeAttribute('src')
    video.load()
  }
})
</script>

<template>
  <video ref="film" :src="src" muted playsinline aria-hidden="true" :class="{ playing }"
    @playing="started" @error="finish" @ended="finish" @waiting="limit(1600)" />
  <button type="button" aria-label="Skip the camera move" @click="emit('skip')">
    Skip <Icon name="chevron-right" :size="15" />
  </button>
</template>

<style scoped>
video { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; opacity: 0 }
.playing { opacity: 1 }
button {
  position: absolute; bottom: clamp(8px,2vw,24px); right: clamp(8px,2vw,24px);
  display: flex; align-items: center; justify-content: center; gap: 4px; padding: 0 16px;
  min-height: 44px; border-radius: 30px; background: #102a3cde; color: var(--ivory); font-size: 14px;
}
button:hover { background: var(--ink-blue) }
</style>
