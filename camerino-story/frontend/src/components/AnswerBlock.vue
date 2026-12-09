<script setup lang="ts">
import { computed } from 'vue'
import type { Card } from '../types'
import { KIND, citesFor, type Cite } from '../ui'
import Icon from './Icon.vue'

const props = defineProps<{ card: Card; cites: Cite[]; active: number | null }>()
const emit = defineEmits<{ cite: [n: number] }>()

const kind = computed(() => KIND[props.card.kind] ?? KIND.info)
const nums = computed(() => citesFor(props.card, props.cites))
const byN = (n: number) => props.cites.find((c) => c.n === n)!

</script>

<template>
  <article class="flex gap-3.5 sm:gap-4">
    <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-soft text-brand-ink">
      <Icon :name="kind.icon" :size="20" />
    </span>
    <div class="min-w-0 flex-1">
      <p class="text-[12px] font-semibold uppercase tracking-[0.06em] text-brand">{{ kind.label }}</p>
      <h3 class="mt-0.5 text-[19px] font-semibold leading-snug tracking-[-0.015em] text-balance">
        {{ card.title }}
      </h3>
      <p class="mt-1.5 max-w-[65ch] text-[17px] leading-[1.6] text-ink-2 text-pretty">
        {{ card.body }}
        <span v-for="n in nums" :key="n" class="cite relative inline-block align-[1px]">
          <button
            type="button"
            class="ml-1 inline-flex h-[22px] min-w-[22px] items-center justify-center rounded-full px-1.5 text-[12px] font-semibold tnum transition-colors"
            :class="active === n ? 'bg-brand text-white' : 'bg-brand-soft text-brand-ink hover:bg-[#cfe9dd]'"
            :aria-label="`Source ${n}: ${byN(n).title}, ${byN(n).domain}`"
            @click="emit('cite', n)"
          >
            {{ n }}
          </button>
          <span
            role="tooltip"
            class="tip pointer-events-none absolute bottom-[calc(100%+8px)] left-1/2 z-20 w-64 -translate-x-1/2 rounded-xl bg-ink px-3 py-2.5 text-left text-[13px] leading-snug text-white shadow-[0_10px_30px_-8px_rgb(0_0_0/0.4)]"
          >
            <span class="line-clamp-2 block font-semibold">{{ byN(n).title }}</span>
            <span class="mt-0.5 block text-white/70">{{ byN(n).domain }}</span>
          </span>
        </span>
      </p>
    </div>
  </article>
</template>

<style scoped>
.tip {
  opacity: 0;
  transform: translate(-50%, 4px);
  transition:
    opacity 0.15s ease,
    transform 0.25s var(--ease-out-expo);
}
@media (hover: hover) {
  .cite:hover .tip,
  .cite:has(:focus-visible) .tip {
    opacity: 1;
    transform: translate(-50%, 0);
  }
}
</style>
