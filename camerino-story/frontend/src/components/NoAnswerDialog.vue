<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { store, askInstead } from '../store'
import Icon from './Icon.vue'

const dialog = ref<HTMLDialogElement>()
const question = ref('')

watch(() => store.noAnswer, async (value) => {
  if (!value) {
    dialog.value?.close()
    return
  }
  question.value = ''
  await nextTick()
  if (store.noAnswer === value) dialog.value?.showModal()
})

function send(text = question.value) {
  if (text.trim()) askInstead(text.trim())
}
function close() {
  store.noAnswer = null
}
</script>

<template>
  <dialog ref="dialog" aria-labelledby="noanswer-title" @cancel.prevent="close" @click.self="close">
    <div v-if="store.noAnswer" class="content">
      <header>
        <span><Icon name="book" :size="19" /> Camerino Story</span>
        <button type="button" class="close" aria-label="Close" @click="close">
          <Icon name="x" :size="20" />
        </button>
      </header>
      <h2 id="noanswer-title">
        {{ store.mode === 'kids' ? 'I don’t know that one yet' : 'I couldn’t verify an answer' }}
      </h2>
      <p v-if="store.noAnswer.question" class="asked">“{{ store.noAnswer.question }}”</p>
      <p>Try a different question about a place, person or tradition in Camerino.</p>
      <form @submit.prevent="send()">
        <label for="noanswer-input" class="sr-only">Another question</label>
        <input id="noanswer-input" v-model="question" type="text" autocomplete="off"
          enterkeyhint="send" placeholder="Ask another question…" autofocus />
        <button type="submit" :disabled="!question.trim()" aria-label="Ask">
          <Icon name="arrow-right" :size="21" />
        </button>
      </form>
      <ul v-if="store.noAnswer.suggestions.length" aria-label="Suggested questions">
        <li v-for="suggestion in store.noAnswer.suggestions" :key="suggestion">
          <button type="button" @click="send(suggestion)">
            {{ suggestion }} <Icon name="arrow-ne" :size="17" />
          </button>
        </li>
      </ul>
    </div>
  </dialog>
</template>

<style scoped>
dialog {
  margin: auto; width: min(94vw, 545px); max-width: none; max-height: 91dvh;
  border-radius: 27px; padding: 0; color: #102a3c; background: #fcf8ee;
  overscroll-behavior: contain; overflow-wrap: anywhere;
}
dialog[open] { animation: rise .5s var(--ease-out-expo) both }
dialog::backdrop { background: #04182a99; backdrop-filter: blur(7px) }
.content { padding: clamp(20px, 4vw, 36px) }
header, header span, form, li button { display: flex; align-items: center; gap: 12px }
header, li button { justify-content: space-between }
header span { color: #894918; font-size: 12px; font-weight: 650; letter-spacing: .14em; text-transform: uppercase }
.close, form button { display: grid; flex: none; place-items: center; width: 43px; height: 43px; border-radius: 50%; background: #f0e5d4 }
.close:hover, form button { background: #ffd37f }
form button:disabled { background: #f0e5d4 }
h2 {
  font: 600 clamp(35px, 5vw, 49px)/1.01 'Cormorant Garamond Variable', Georgia, serif;
  margin: 20px 0; letter-spacing: -.037em; text-wrap: balance;
}
p { color: #3b5062; line-height: 1.52 }
.asked { font-weight: 600; margin-bottom: 12px; max-height: 14dvh; overflow-y: auto }
form {
  margin-top: 21px; padding: 6px 6px 6px 18px; border-radius: 40px;
  background: #fffdf6; border: 1px solid #cabda6;
}
input { min-width: 0; flex: 1; outline: none; font-size: 16px }
form:focus-within { outline: 2px solid #995923; outline-offset: 3px }
ul { margin-top: 22px }
li { border-top: 1px solid #d5ccba }
li button { width: 100%; text-align: left; padding-block: 13px; font-size: 15px; font-weight: 550 }
li button:hover { color: #894918 }
li svg { flex: none }
</style>
