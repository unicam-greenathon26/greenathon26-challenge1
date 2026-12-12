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
  <div class="composer">
    <form
      class="field"
      @submit.prevent="send"
    >
      <Icon name="spark" :stroke="1.65" :size="22" />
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
        class="send"
        :disabled="!q.trim() || !!store.pendingQuestion"
        aria-label="Send question"
      >
        <span v-if="store.pendingQuestion" class="h-4 w-4 animate-spin rounded-full border-2 border-ink-3/40 border-t-ink-3" />
        <Icon v-else name="arrow-right" :size="20" :stroke="2.2" />
      </button>
    </form>
  </div>
</template>

<style scoped>
.composer {
  position: fixed; inset: auto 0 0 var(--cover-width); pointer-events: none; z-index: 20;
  padding: 40px clamp(36px,6vw,108px) max(26px,env(safe-area-inset-bottom));
  background: linear-gradient(transparent, #fcf8eef9 52%);
}
.field {
  display: flex; align-items: center; gap: 14px; max-width: 780px; margin: auto;
  padding: 8px 8px 8px 21px; border: 1px solid #b6aa95; border-radius: 40px;
  pointer-events: auto; color: #102a3c; background: #fffdf6;
  box-shadow: 0 8px 24px #4335211a;
}
.field:focus-within { outline: 2px solid #9a5d27; outline-offset: 3px }
.send { display: grid; place-items: center; border-radius: 50%; width: 44px; height: 44px; flex: none; background: #ffd37f; transition: background .25s }
.send:not(:disabled):hover { background: #ffbd51 }
.send:disabled { background: #f0e5d4 }
@media (max-width: 860px) {
  .composer { left: 0; padding: 33px max(env(safe-area-inset-left), 15px) max(15px,env(safe-area-inset-bottom)) }
  .field { gap: 8px; padding: 6px 6px 6px 16px }
}
</style>
