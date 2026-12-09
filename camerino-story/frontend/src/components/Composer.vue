<script setup lang="ts">
import { ref } from 'vue'
import { store, ask } from '../store'
import Icon from './Icon.vue'

const q = ref('')

function send() {
  const t = q.value.trim()
  if (!t || store.pendingQuestion) return
  ask(t)
  q.value = ''
}
</script>

<template>
  <div class="pointer-events-none fixed inset-x-0 bottom-0 z-20 px-4 pb-[max(1rem,env(safe-area-inset-bottom))] pt-10">
    <form
      class="pointer-events-auto mx-auto flex h-14 max-w-[720px] items-center gap-2 rounded-full border border-white/60 bg-paper/95 pl-5 pr-2 shadow-[0_14px_40px_-12px_rgb(0_0_0/0.6)] backdrop-blur-xl transition-[border-color,box-shadow] focus-within:border-brand"
      @submit.prevent="send"
    >
      <label for="ask-input" class="sr-only">Ask another question</label>
      <input
        id="ask-input"
        v-model="q"
        type="text"
        autocomplete="off"
        enterkeyhint="send"
        :placeholder="store.mode === 'kids' ? 'Ask me anything else…' : 'Ask another question…'"
        class="h-full min-w-0 flex-1 bg-transparent text-[17px] outline-none placeholder:text-ink-3"
      />
      <button
        type="submit"
        class="flex h-10 w-10 items-center justify-center rounded-full bg-brand text-white transition-colors hover:bg-brand-strong disabled:bg-well-2 disabled:text-ink-3"
        :disabled="!q.trim() || !!store.pendingQuestion"
        aria-label="Send question"
      >
        <span v-if="store.pendingQuestion" class="h-4 w-4 animate-spin rounded-full border-2 border-ink-3/40 border-t-ink-3" />
        <Icon v-else name="arrow-up" :size="20" :stroke="2.2" />
      </button>
    </form>
  </div>
</template>
