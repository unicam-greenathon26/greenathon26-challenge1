<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { allowMotionClip, paused, reducedMotion, reducedData, connection } from '../landscape'

const props = defineProps<{ visible: boolean }>()
const loaded = ref(false)
const moving = ref(false)

// The painting, the lights and the silhouette share an 880-unit view.
// Keep the cloud deck behind the cypresses, belfries and tiled roofs.
function contour(edge: [number, number][]) {
  const points = edge.map(([x, y]) => `${100*x/880}% ${100*y/495.263}%`)
  return `polygon(0 0, ${points.join(', ')}, 100% 0)`
}

const skyline = contour([
  [0,206], [40,204], [105,212], [150,220], [214,211], [289,222], [366,210],
  [396,201], [423,202], [457,195], [493,198], [527,196], [553,190], [599,190],
  [619,183], [627,182], [635,164], [640,173], [646,156], [649,165], [652,154],
  [656,164], [687,151], [708,154], [710,113], [721,85], [732,110], [735,132],
  [756,126], [759,93], [769,65], [780,90], [788,126], [811,135], [818,122],
  [822,132], [829,118], [837,127], [853,126], [864,126], [870,112], [875,127], [880,122],
])

function update() {
  moving.value = props.visible && !document.hidden && allowMotionClip()
  // Keep the layer in place when paused. Don't fetch it for a still visit.
  if (moving.value) loaded.value = true
}

watch([paused, () => props.visible], update)
onMounted(() => {
  for (const pref of [reducedMotion, reducedData, connection]) pref?.addEventListener?.('change', update)
  document.addEventListener('visibilitychange', update)
  update()
})
onBeforeUnmount(() => {
  for (const pref of [reducedMotion, reducedData, connection]) pref?.removeEventListener?.('change', update)
  document.removeEventListener('visibilitychange', update)
})
</script>

<template>
  <div v-if="loaded" class="air" :class="{ moving }">
    <div class="depth" :style="{ clipPath: skyline }">
      <i class="cirrus"></i>
      <i class="silk"></i>
    </div>
  </div>
</template>

<style scoped>
.depth { position: absolute; inset: 0 }
.depth :where(i) {
  position: absolute; width: 200%; left: 0;
  mask: url('/panorama/air.webp') repeat-x 0 0 / 50% 200%;
  background: #fffaf0;
  animation-name: wind; animation-timing-function: linear;
  animation-iteration-count: infinite; animation-play-state: paused;
  transition: background-color 1.2s, opacity 1.2s;
}
.moving i { animation-play-state: running }
@keyframes wind { to { transform: translateX(-50%) } }
.cirrus { top: 3%; height: 24%; opacity: .46; animation-duration: 150s; animation-delay: -82s }
.silk { top: 22.4%; height: 18.8%; opacity: .55; animation-duration: 98s; animation-delay: -18s }
.sunset .cirrus { background: #ffb18d; opacity: .42 }
.sunset .silk { background: #ffbc89; opacity: .54 }
.night .cirrus { background: #91b5ed; opacity: .26 }
.night .silk { background: #7e94e9; opacity: .21 }
@supports not (mask-image: linear-gradient(black,transparent)) { .air { display: none } }
</style>
