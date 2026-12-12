<script setup lang="ts">
import BookFilm from './BookFilm.vue'
import Icon from './Icon.vue'

defineProps<{ game: string }>()
const flight = import.meta.env.BASE_URL + 'game/?film=flight'
</script>

<template>
  <section id="pip" aria-labelledby="pip-title">
    <BookFilm />
    <div class="invitation">
      <div class="edition"><Icon name="spark" :size="24" /> Kids mode</div>
      <h2 id="pip-title">Meet <i>Pip.</i></h2>
      <p>Walk the festival route with a little owl. Spot six hidden details to earn a rosette.</p>
      <div class="choices">
        <a :href="game" class="enter"><Icon name="gamepad" :size="22" /> Play with Pip</a>
        <a :href="flight" class="watch">
          <Icon name="play" :size="15" /> Watch Pip fly <span>30s</span>
        </a>
      </div>
    </div>
  </section>
</template>

<style scoped>
#pip {
  --dusk: #0c273a;
  position: relative; isolation: isolate; display: grid; align-items: center;
  text-align: left; color: var(--ivory); background: var(--dusk); overflow: hidden;
  border-radius: 5px; outline: 1px solid #bc976e99; outline-offset: 6px;
  margin: clamp(20px, 2vw, 36px) 0 clamp(54px, 5vw, 88px); scroll-margin-top: 20px;
}
#pip :deep(:focus-visible) { outline: 2px solid var(--gold); outline-offset: 4px }
.book { grid-area: 1/1; width: 68%; height: 100%; justify-self: end }
.invitation {
  grid-area: 1/1; width: 37%; margin-left: 5%; padding-block: 36px; position: relative;
}
.edition, .choices, a { display: flex; align-items: center }
.edition {
  color: var(--gold); white-space: nowrap; text-transform: uppercase; letter-spacing: .22em; gap: 12px;
  font-size: clamp(11px, .87vw, 14px); font-weight: 600;
}
.edition::after { content: ''; width: 52px; height: 1px; background: currentColor; opacity: .7 }
h2 {
  margin: clamp(14px, 1.4vw, 26px) 0 clamp(14px, 1.2vw, 24px);
  font: 500 clamp(62px, 7.4vw, 136px)/.97 var(--serif);
  font-size-adjust: .386; letter-spacing: -.055em;
}
i { color: var(--gold) }
p {
  max-width: 32ch; color: #f0eee7; font-size: clamp(16px, 1.36vw, 23px);
  line-height: 1.5; letter-spacing: -.01em; text-wrap: pretty;
}
.choices {
  margin-top: clamp(25px, 2.4vw, 42px); flex-wrap: wrap; gap: 12px clamp(21px, 2.1vw, 36px);
  font-size: clamp(14px, 1.12vw, 19px); font-weight: 560;
}
a { min-height: 46px; gap: 9px; transition: background .28s, color .28s }
.enter { background: var(--gold); color: var(--ink-blue); padding: 1em 1.5em; border-radius: 42px; font-weight: 650 }
.enter:hover { background: var(--ivory) }
.enter :deep(svg) { transition: transform .39s var(--ease-out-expo) }
.guide:not(.still) .enter:hover :deep(svg) { transform: rotate(-15deg) scale(1.13) }
.watch:hover { color: var(--gold) }
.watch span { color: #c9d4db; font-size: .88em; font-weight: 450; padding-left: 9px; border-left: 1px solid #94a5b1 }
@media (min-width: 901px) and (max-width: 1100px) {
  .invitation { width: 39%; margin-left: 4%; padding-block: 22px }
  .choices { gap: 4px 16px }
  .enter { padding: .8em 1.15em }
  .watch { gap: 6px }
}
@media (max-width: 900px) {
  #pip { display: block; text-align: center }
  .book { width: 100%; height: auto }
  .invitation { width: auto; margin: auto; padding: 18px 22px 40px }
  .edition, .choices { justify-content: center }
  .edition::before { content: ''; width: 52px; height: 1px; background: currentColor; opacity: .7 }
  h2 { font-size: clamp(57px, 12vw, 90px) }
  p { margin: auto; text-wrap: balance; max-width: 37ch }
  .choices { gap: 5px 25px }
}
@media (max-width: 440px) {
  .invitation { padding: 18px 16px 21px }
  .edition::before, .edition::after { width: min(10vw, 42px) }
  p { font-size: 15px }
  .choices { flex-direction: column; margin-top: 21px }
  .enter { min-width: 86%; justify-content: center }
}
</style>
