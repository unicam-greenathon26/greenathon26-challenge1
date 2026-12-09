<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { Image } from '../types'
import { domain } from '../ui'
import Icon from './Icon.vue'

// Sfondo di una scena: le immagini si alternano in dissolvenza, con un lento zoom.
const props = defineProps<{ images: Image[] }>()

const failed = ref(new Set<string>())
const shown = computed(() => props.images.filter((i) => !failed.value.has(i.url)))
const i = ref(0)
const current = computed(() => shown.value[i.value % Math.max(shown.value.length, 1)] ?? null)

let timer: ReturnType<typeof setInterval> | undefined
const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
function play() {
  clearInterval(timer)
  if (!reduced && shown.value.length > 1) timer = setInterval(() => (i.value = (i.value + 1) % shown.value.length), 6000)
}
onMounted(play)
onBeforeUnmount(() => clearInterval(timer))
watch(() => shown.value.length, play)

function go(n: number) {
  i.value = n
  play()
}
function onError(url: string) {
  failed.value = new Set([...failed.value, url])
}
</script>

<template>
  <div class="absolute inset-0 overflow-hidden bg-[#0d2a20]">
    <!-- niente foto: un fondo pieno, scuro, che regge comunque il testo bianco -->
    <div v-if="!shown.length" class="absolute inset-0 bg-[radial-gradient(120%_80%_at_20%_10%,#1b6b4d_0%,#0d2a20_60%,#081a14_100%)]" />
    <img
      v-for="(img, n) in shown"
      :key="img.url"
      :src="img.url"
      :alt="n === i % shown.length ? img.alt : ''"
      class="kenburns absolute inset-0 h-full w-full object-cover"
      :class="n === i % shown.length ? 'is-on opacity-100' : 'opacity-0'"
      @error="onError(img.url)"
    />
    <!-- velo: rende leggibile il titolo in alto e le card in basso su qualsiasi foto -->
    <div class="absolute inset-0 bg-[linear-gradient(180deg,rgb(0_0_0/0.55)_0%,rgb(0_0_0/0.15)_35%,rgb(0_0_0/0.25)_60%,rgb(0_0_0/0.7)_100%)]" />

    <div v-if="current" class="absolute right-3 top-[72px] flex max-w-[60%] items-center gap-2 sm:right-6">
      <div v-if="shown.length > 1" class="flex gap-1.5 rounded-full bg-black/35 px-2 py-2 backdrop-blur-md">
        <button
          v-for="(img, n) in shown"
          :key="img.url"
          type="button"
          class="h-1.5 rounded-full transition-all duration-500"
          :class="n === i % shown.length ? 'w-5 bg-white' : 'w-1.5 bg-white/50 hover:bg-white/80'"
          :aria-label="`Show photo ${n + 1} of ${shown.length}`"
          @click="go(n)"
        />
      </div>
      <a
        v-if="current.source_page_url"
        :href="current.source_page_url"
        target="_blank"
        rel="noopener"
        class="flex min-w-0 items-center gap-1.5 rounded-full bg-black/35 px-3 py-1.5 text-[12px] font-medium text-white backdrop-blur-md transition-colors hover:bg-black/55"
      >
        <span class="truncate">Photo: {{ current.credit || domain(current.source_page_url) }}</span>
        <Icon name="external" :size="13" />
      </a>
      <span v-else-if="current.credit" class="truncate rounded-full bg-black/35 px-3 py-1.5 text-[12px] font-medium text-white backdrop-blur-md">
        Photo: {{ current.credit }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.kenburns {
  transform: scale(1.04);
  transition-property: opacity, transform;
  transition-duration: 1.4s, 9s;
  transition-timing-function: ease-in-out, linear;
}
.kenburns.is-on {
  transform: scale(1.12);
}
</style>
