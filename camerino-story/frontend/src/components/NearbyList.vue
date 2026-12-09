<script setup lang="ts">
import { computed, useId } from 'vue'
import { store, ask } from '../store'
import { meters, nearbyMeta } from '../ui'
import Icon from './Icon.vue'

const hid = useId()
const items = computed(() => [...store.nearby].sort((a, b) => a.distance_m - b.distance_m).slice(0, 6))
</script>

<template>
  <section v-if="items.length" :aria-labelledby="hid">
    <div class="flex items-baseline justify-between gap-3">
      <h2 :id="hid" class="text-[19px] font-bold tracking-[-0.02em]">Nearby</h2>
      <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener" class="text-[12px] text-ink-3 hover:text-ink-2">From OpenStreetMap</a>
    </div>
    <ul class="mt-2 divide-y divide-line">
      <li v-for="n in items" :key="n.name + n.lat">
        <button
          type="button"
          class="flex w-full items-center gap-3 rounded-xl py-2.5 pr-1 text-left transition-colors hover:bg-well disabled:opacity-60"
          :disabled="!!store.pendingQuestion"
          :title="`Ask about ${n.name}`"
          @click="ask(`What can you tell me about ${n.name}?`)"
        >
          <span class="flex h-9 w-9 items-center justify-center rounded-full bg-well text-ink-2">
            <Icon :name="nearbyMeta(n).icon" :size="18" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block truncate text-[15px] font-semibold">{{ n.name }}</span>
            <span class="block truncate text-[13px] text-ink-3">{{ nearbyMeta(n).label }}</span>
          </span>
          <span class="tnum text-[13px] text-ink-3">{{ meters(n.distance_m) }}</span>
        </button>
      </li>
    </ul>
  </section>
</template>
