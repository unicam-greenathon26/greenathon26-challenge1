<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import type { Cite } from '../ui'
import Icon from './Icon.vue'

const props = defineProps<{ cites: Cite[]; active: number | null }>()
const items = ref<HTMLElement[]>([])

watch(
  () => props.active,
  async (n) => {
    if (n == null) return
    await nextTick()
    const source = items.value.find((el) => el.dataset.source === String(n))
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
    source?.scrollIntoView({ behavior: reduced ? 'instant' : 'smooth', block: 'nearest' })
  },
)
</script>

<template>
  <section v-if="cites.length" class="references" :aria-label="`${cites.length} sources`">
    <h3>Sources</h3>
    <ol>
      <li v-for="c in cites" :key="c.url" ref="items" :data-source="c.n">
        <a :href="c.url" target="_blank" rel="noopener" :class="{ highlight: active === c.n }">
          <span class="number tnum">{{ c.n }}</span>
          <span class="ref-title">{{ c.title }}<small>{{ c.domain }}</small></span>
          <Icon name="arrow-ne" :size="17" />
        </a>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.references { min-width: 0 }
h3 { font-weight: 650; font-size: 19px; margin-bottom: 12px }
li { scroll-margin-block: 96px 132px }
ol { display: grid; gap: 5px }
a {
  display: flex; align-items: center; gap: 12px; color: #173144;
  padding: 11px 14px; border-radius: 13px;
  background: #e8dfce6b; transition: background .3s;
}
a:hover { background: #efe5d2 }
a.highlight { background: #ffe1a3 }
.number {
  flex-shrink: 0; width: 28px; height: 28px; display: grid; place-items: center;
  font-size: 13px; font-weight: 600; background: #fffaf0; border-radius: 50%;
}
.ref-title { font-size: 15px; line-height: 1.3; font-weight: 600; flex: 1; overflow-wrap: anywhere }
small { display: block; font-size: 13px; font-weight: 450; margin-top: 3px; color: #4a5861 }
</style>
