<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import type { Cite } from '../ui'

const props = defineProps<{ cites: Cite[]; active: number | null }>()
const items = ref<HTMLElement[]>([])

// La firma: toccare una citazione porta in vista la sua fonte e la illumina.
watch(
  () => props.active,
  async (n) => {
    if (n == null) return
    await nextTick()
    const el = items.value[n - 1]
    el?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' })
  },
)
</script>

<template>
  <section v-if="cites.length" :aria-label="`${cites.length} sources`">
    <h4 class="text-[13px] font-semibold text-ink-3">Sources</h4>
    <ol class="rail -mx-5 mt-2.5 flex gap-2.5 overflow-x-auto scroll-px-5 px-5 pb-1 sm:-mx-1 sm:scroll-px-1 sm:px-1">
      <li v-for="c in cites" :key="c.url" ref="items" class="shrink-0">
        <a
          :href="c.url"
          target="_blank"
          rel="noopener"
          class="flex h-full w-[220px] flex-col justify-between gap-3 rounded-2xl p-3.5 transition-[background-color,box-shadow] duration-300"
          :class="active === c.n ? 'bg-brand-soft ring-2 ring-brand' : 'bg-well hover:bg-well-2'"
        >
          <span class="line-clamp-2 text-[14px] font-semibold leading-snug text-ink">{{ c.title }}</span>
          <span class="flex items-center gap-2 text-[12px] text-ink-3">
            <span
              class="tnum flex h-5 min-w-5 items-center justify-center rounded-full px-1 text-[11px] font-semibold"
              :class="active === c.n ? 'bg-brand text-white' : 'bg-paper text-ink-2'"
            >{{ c.n }}</span>
            <span class="truncate">{{ c.domain }}</span>
          </span>
        </a>
      </li>
    </ol>
  </section>
</template>
