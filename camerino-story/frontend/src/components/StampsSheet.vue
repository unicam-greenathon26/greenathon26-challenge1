<script setup lang="ts">
import { ref, watch } from 'vue'
import { store } from '../store'
import Icon from './Icon.vue'

const open = defineModel<boolean>('open', { required: true })
const dlg = ref<HTMLDialogElement | null>(null)

watch(open, (v) => {
  if (v) dlg.value?.showModal()
  else dlg.value?.close()
})

const fmt = (iso: string) => new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' })
</script>

<template>
  <dialog
    ref="dlg"
    class="sheet m-0 mt-auto w-full max-w-none rounded-t-[28px] bg-paper p-0 text-ink sm:m-auto sm:max-w-[520px] sm:rounded-[28px]"
    aria-labelledby="stamps-title"
    @close="open = false"
    @click.self="open = false"
  >
    <div class="px-5 pb-[max(1.5rem,env(safe-area-inset-bottom))] pt-3 sm:px-7 sm:pt-6">
      <div class="mx-auto mb-3 h-1.5 w-10 rounded-full bg-line sm:hidden" />
      <div class="flex items-center justify-between gap-3">
        <h2 id="stamps-title" class="text-[22px] font-bold tracking-[-0.02em]">My stamps</h2>
        <button type="button" class="flex h-9 w-9 items-center justify-center rounded-full bg-well text-ink-2 hover:bg-well-2" aria-label="Close" @click="open = false">
          <Icon name="x" :size="18" />
        </button>
      </div>
      <p class="mt-1 text-[15px] text-ink-3">
        {{ store.stamps.length ? 'Every place you explore in kids mode earns a stamp. Missions add a star.' : 'No stamps yet. Explore a place in kids mode to earn your first one.' }}
      </p>

      <ul v-if="store.stamps.length" class="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
        <li
          v-for="s in store.stamps"
          :key="s.key"
          class="flex aspect-square flex-col justify-between rounded-2xl border-2 border-dashed border-brand/35 bg-brand-soft p-3.5"
        >
          <span class="flex items-center justify-between text-brand">
            <Icon name="stamps" :size="22" />
            <span v-if="s.missions.length" class="flex items-center gap-0.5 text-[13px] font-semibold text-sun-ink">
              <Icon name="star" :size="15" class="fill-sun text-sun" />{{ s.missions.length }}
            </span>
          </span>
          <span>
            <span class="line-clamp-2 block text-[15px] font-semibold leading-tight text-brand-ink">{{ s.name }}</span>
            <span class="tnum mt-1 block text-[13px] text-brand-ink/70">{{ fmt(s.date) }}</span>
          </span>
        </li>
      </ul>
      <div v-else class="mt-5 flex aspect-[3/1] items-center justify-center rounded-2xl border-2 border-dashed border-line text-ink-3">
        <Icon name="stamps" :size="28" />
      </div>
    </div>
  </dialog>
</template>

<style scoped>
.sheet::backdrop {
  background: rgb(18 22 20 / 0.4);
}
.sheet[open] {
  animation: sheet-up 0.45s var(--ease-out-expo);
}
@keyframes sheet-up {
  from {
    transform: translateY(24px);
    opacity: 0;
  }
}
</style>
