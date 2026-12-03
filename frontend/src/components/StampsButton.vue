<script setup lang="ts">
import { ref } from 'vue'
import { store } from '../store'
import Icon from './Icon.vue'
import StampsSheet from './StampsSheet.vue'

const open = ref(false)
</script>

<template>
  <template v-if="store.mode === 'kids' || store.stamps.length">
    <button
      type="button"
      class="flex h-10 items-center gap-1.5 rounded-full bg-well px-3 text-[14px] font-semibold text-ink-2 transition-colors hover:bg-well-2"
      :aria-label="`My stamps: ${store.stamps.length}`"
      @click="open = true"
    >
      <Icon name="stamps" :size="18" />
      <span class="tnum">{{ store.stamps.length }}</span>
    </button>
    <StampsSheet v-model:open="open" />
  </template>
</template>
