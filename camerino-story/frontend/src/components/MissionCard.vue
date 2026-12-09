<script setup lang="ts">
import { ref } from 'vue'
import { completeMission, missionDone } from '../store'
import Icon from './Icon.vue'

const props = defineProps<{ mission: string }>()
const done = ref(missionDone(props.mission))

function finish() {
  done.value = true
  completeMission(props.mission)
}
</script>

<template>
  <section class="rounded-[22px] bg-sun-soft p-4 sm:p-5" aria-label="Your mission">
    <div class="flex items-start gap-3.5">
      <span class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-sun text-ink">
        <Icon name="target" :size="20" />
      </span>
      <div class="min-w-0 flex-1 pt-1.5">
        <p class="text-[18px] font-semibold leading-snug text-ink text-pretty">{{ mission }}</p>
      </div>
    </div>
    <button
      type="button"
      class="mt-4 flex h-12 w-full items-center justify-center gap-2 rounded-2xl text-[16px] font-semibold transition-colors"
      :class="done ? 'bg-paper text-brand' : 'bg-ink text-white hover:bg-[#2a302d]'"
      :disabled="done"
      @click="finish"
    >
      <Icon :name="done ? 'check' : 'star'" :size="20" :stroke="2.2" />
      {{ done ? 'Mission complete' : 'I did it!' }}
    </button>
  </section>
</template>
