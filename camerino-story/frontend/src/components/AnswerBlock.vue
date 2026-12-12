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
  <article class="answer">
    <p class="category"><Icon :name="kind.icon" :size="19" :stroke="1.7" /> {{ kind.label }}</p>
    <h3>{{ card.title }}</h3>
    <p class="text">
      {{ card.body }}
      <button
        v-for="n in nums" :key="n" type="button" class="cite tnum" :class="{ active: active === n }"
        :title="byN(n).title + ' · ' + byN(n).domain"
        :aria-label="`Source ${n}: ${byN(n).title}, ${byN(n).domain}`"
        @click="emit('cite', n)"
      >{{ n }}</button>
    </p>
  </article>
</template>

<style scoped>
.answer { overflow-wrap: anywhere; min-width: 0 }
.category {
  display: flex; align-items: center; gap: 10px;
  color: #885224; font-size: 12px; font-weight: 650;
  letter-spacing: .14em; text-transform: uppercase;
}
h3 {
  color: #102a3c; margin-top: 12px;
  font: 610 clamp(32px, 2.8vw, 52px)/1.07 'Cormorant Garamond Variable', Georgia, serif;
  letter-spacing: -.036em; text-wrap: balance;
}
.text {
  max-width: 64ch; margin-top: 14px; color: #283f4d;
  font-size: clamp(17px, 1.24vw, 21px); line-height: 1.59; text-wrap: pretty;
}
.cite {
  display: inline-grid; place-items: center; margin-left: 5px;
  border-radius: 50%; width: 26px; height: 26px; vertical-align: 2px;
  background: #e9ddc9; color: #61401f; font-size: 13px; font-weight: 650;
  transition: background .2s, color .2s, transform .2s;
}
.cite:hover, .cite.active { background: #173144; color: white; transform: translateY(-2px) }
@media (max-width: 650px) {
  .text { margin-top: 12px }
  .cite { width: 29px; height: 29px; vertical-align: 1px }
}
</style>
