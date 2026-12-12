<script setup lang="ts">
import { backdrop, paused } from '../landscape'
import { store, cancelSearch } from '../store'
import Wordmark from './Wordmark.vue'
</script>

<template>
  <main class="waiting" aria-busy="true" :class="{ paused }" :style="{ '--scene': `url('${backdrop}')` }">
    <Wordmark />
    <button type="button" @click="cancelSearch">Cancel search</button>
    <div>
      <svg class="compass" viewBox="0 0 100 100" fill="none" stroke="currentColor" aria-hidden="true">
        <circle cx="50" cy="50" r="44" stroke-dasharray="1 4.76" stroke-width="4" />
        <circle cx="50" cy="50" r="35.5" opacity=".6" />
        <path d="M22 22l56 56M22 78l56-56" />
        <path d="M50 0l7 43 43 7-43 7-7 43-7-43-43-7 43-7z" stroke="none" fill="currentColor" />
        <circle cx="50" cy="50" r="4" fill="#102a3c" />
      </svg>
      <h1>{{ store.startingQuestion || 'What can I do here?' }}</h1>
      <p role="status">
        {{ store.searchingArchive ? 'Looking for matching archive entries' : store.startingQuestion ? 'Searching local sources' : 'Finding places near you' }}<span aria-hidden="true">…</span>
      </p>
    </div>
  </main>
</template>

<style scoped>
.waiting {
  position: relative; display: grid; place-items: center;
  min-height: 100dvh; padding: 100px 6vw; text-align: center;
  background: linear-gradient(165deg, #04192ed6, #09233bab 50%, #031427ed), var(--scene) 61% center / cover;
  color: #fffaf0;
}
.waiting :deep(.wordmark) { position: absolute; top: max(4svh,24px,env(safe-area-inset-top)); left: 5vw }
button {
  position: absolute; top: max(4svh,24px,env(safe-area-inset-top)); right: 5vw;
  padding: 10px 17px; font-size: 15px; border: 1px solid #fff9; border-radius: 100px;
}
button:hover { background: #ffffff29 }
@media (max-width: 430px) {
  button { font-size: 13px; padding: 9px 13px }
  .waiting :deep(.wordmark) { font-size: 21px }
}
@media (max-width: 350px) {
  .waiting :deep(.wordmark span) { display:none }
}
.compass { width: clamp(52px,7vw,100px); margin: 0 auto clamp(24px,4vh,58px); color: #ffda97; animation: turn 6s ease infinite }
h1 {
  font: 520 clamp(38px, 5.25vw, 94px)/1.01 'Cormorant Garamond Variable', Georgia, serif;
  max-width: 24ch; margin-inline: auto; overflow-wrap: anywhere; letter-spacing: -.035em; text-wrap: balance;
  animation: rise .75s var(--ease-out-expo) backwards;
}
p { margin-top: 25px; font-size: clamp(15px,1.2vw,20px) }
p span { animation: pulse 1.33s ease-in-out infinite alternate }
.paused .compass, .paused p span { animation: none }
@keyframes pulse { from { opacity: .2 } }
@keyframes turn {
  0%, 100% { transform: rotate(-20deg) }
  32% { transform: rotate(30deg) }
  62% { transform: rotate(12deg) }
}
@media (max-height: 520px) {
  .waiting { padding: 80px 5vw 30px }
  .compass { width: 42px; margin-bottom: 12px }
  h1 { font-size: 34px }
}
</style>
