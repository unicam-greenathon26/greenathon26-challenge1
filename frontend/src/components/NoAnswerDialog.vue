<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { store, askInstead } from '../store'
import Icon from './Icon.vue'

// Nessuna fonte verificata risponde: invece di una sezione "non lo so", si chiede un'altra domanda.
const q = ref('')
const input = ref<HTMLInputElement | null>(null)
const open = computed(() => !!store.noAnswer)
const kids = computed(() => store.mode === 'kids')

watch(open, async (v) => {
  if (!v) return
  q.value = ''
  await nextTick()
  input.value?.focus()
})

function send(text = q.value) {
  const t = text.trim()
  if (t) askInstead(t)
}
const close = () => (store.noAnswer = null)
</script>

<template>
  <Transition name="dialog">
    <div v-if="store.noAnswer" class="fixed inset-0 z-50 flex items-end justify-center p-3 sm:items-center sm:p-6" @keydown.esc="close">
      <div class="absolute inset-0 bg-[#081a14]/55 backdrop-blur-sm" @click="close" />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="noanswer-title"
        class="panel relative w-full max-w-[520px] rounded-[28px] bg-paper p-6 shadow-[0_30px_80px_-20px_rgb(0_0_0/0.6)] sm:p-7"
      >
        <button
          type="button"
          class="absolute right-4 top-4 flex h-9 w-9 items-center justify-center rounded-full text-ink-3 transition-colors hover:bg-well hover:text-ink"
          aria-label="Close"
          @click="close"
        >
          <Icon name="x" :size="18" />
        </button>

        <span class="flex h-11 w-11 items-center justify-center rounded-2xl bg-sun-soft text-sun-ink">
          <Icon name="info" :size="22" />
        </span>
        <h2 id="noanswer-title" class="mt-4 pr-8 text-[24px] font-bold leading-tight tracking-[-0.025em] text-balance">
          {{ kids ? 'Hmm, I don’t know that one!' : 'I don’t have a verified answer for that' }}
        </h2>
        <p v-if="store.noAnswer.question" class="mt-2 text-[15px] text-ink-3">“{{ store.noAnswer.question }}”</p>
        <p class="mt-3 text-[16px] leading-relaxed text-ink-2 text-pretty">
          None of our verified pages about Camerino cover it, and we’d rather not guess. Try asking something else.
        </p>

        <form class="mt-5" @submit.prevent="send()">
          <label for="noanswer-input" class="sr-only">Another question</label>
          <div
            class="flex h-14 items-center gap-2 rounded-2xl bg-well pl-4 pr-2 ring-1 ring-transparent transition-[box-shadow,background-color] focus-within:bg-paper focus-within:ring-2 focus-within:ring-brand"
          >
            <input
              id="noanswer-input"
              ref="input"
              v-model="q"
              type="text"
              autocomplete="off"
              enterkeyhint="send"
              placeholder="Ask another question…"
              class="h-full min-w-0 flex-1 bg-transparent text-[17px] outline-none placeholder:text-ink-3"
            />
            <button
              type="submit"
              class="flex h-10 w-10 items-center justify-center rounded-xl bg-brand text-white transition-colors hover:bg-brand-strong disabled:bg-well-2 disabled:text-ink-3"
              :disabled="!q.trim()"
              aria-label="Ask"
            >
              <Icon name="arrow-up" :size="20" :stroke="2.2" />
            </button>
          </div>
        </form>

        <template v-if="store.noAnswer.suggestions.length">
          <h3 class="mt-6 text-[13px] font-semibold text-ink-3">Or try one of these</h3>
          <ul class="mt-2 divide-y divide-line">
            <li v-for="s in store.noAnswer.suggestions" :key="s">
              <button
                type="button"
                class="flex w-full items-center gap-3 py-3 text-left text-[16px] font-medium text-ink transition-colors hover:text-brand-ink"
                @click="send(s)"
              >
                <span class="flex-1 text-pretty">{{ s }}</span>
                <Icon name="arrow-right" :size="18" class="text-brand" />
              </button>
            </li>
          </ul>
        </template>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.dialog-enter-active,
.dialog-leave-active {
  transition: opacity 0.25s ease;
}
.dialog-enter-active .panel,
.dialog-leave-active .panel {
  transition: transform 0.45s var(--ease-out-expo);
}
.dialog-enter-from,
.dialog-leave-to {
  opacity: 0;
}
.dialog-enter-from .panel,
.dialog-leave-to .panel {
  transform: translateY(16px) scale(0.98);
}
</style>
