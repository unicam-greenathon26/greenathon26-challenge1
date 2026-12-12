<script setup lang="ts">
import { backdrop } from '../landscape'
import { linkedSite, sites } from '../atlas'
import AtlasCredits from './AtlasCredits.vue'
import { computed, onMounted, ref } from 'vue'
import { savedOnly, type Reading } from '../archive'
import { featuredPlaces } from '../places'
import { reset, start } from '../store'
import Icon from './Icon.vue'
import Wordmark from './Wordmark.vue'

const props = defineProps<{ reading: Reading }>()
const places = featuredPlaces()
const atlas = import.meta.env.BASE_URL + 'atlas/'
const mapURL = linkedSite() >= 0 ? location.href : null

function goBack() {
  reset()
  if (mapURL) history.replaceState(null, '', mapURL)
}

const related = computed(() => places.filter((p) => p.q !== props.reading.question))
const photo = computed(() => {
  const q = props.reading.question
  return places.find((p) => p.q === q || q.toLowerCase().includes(p.name.toLowerCase()))
    ?? (/san venanzio/i.test(q) ? places[3] : undefined)
})
const model = computed(() => !photo.value && sites.find(site => site.question === props.reading.question))
// Some catalogue captions italicize a building name with *asterisks*.
// Let Vue escape each part, including any markup in the source.
const captionParts = (text: string) => text.split(/\*([^*\n]+)\*/g)
const next = ref('')
const title = ref<HTMLHeadingElement>()
onMounted(() => title.value?.focus({ preventScroll: true }))

function submit(question = next.value) {
  if (question.trim()) start({ question: question.trim() })
}
</script>

<template>
  <main class="reading">
    <div class="cover">
      <picture v-if="model">
        <source media="(max-width: 830px) and (min-aspect-ratio: 1/1)" :srcset="atlas + 'wide/' + model.id + '.webp'">
        <img :src="atlas + 'tall/' + model.id + '.webp'" :alt="'Illustrated model of ' + model.name">
      </picture>
      <img v-else :src="photo?.img ?? backdrop" :alt="photo?.alt ?? ''" :class="photo?.pos" />
      <header>
        <Wordmark />
        <button type="button" class="back" @click="goBack"><Icon name="arrow-left" :size="18" />
          {{ mapURL ? 'Back to map' : 'Back' }}
        </button>
      </header>
      <div>
        <span class="kicker"><Icon name="book" :size="20" /> {{ reading.nearby ? 'Near you' : 'Your question' }}</span>
        <h1 ref="title" tabindex="-1">{{ reading.question }}</h1>
        <a v-if="reading.nearby" class="credit" href="https://www.openstreetmap.org/copyright"
          target="_blank" rel="noopener">Location data © OpenStreetMap contributors</a>
      </div>
    </div>

    <section aria-labelledby="archive-title">
      <h2 id="archive-title">From the <i>archive</i></h2>
      <p v-if="savedOnly" class="note">You’re browsing saved notes. Open a source to read the full account.</p>
      <p v-else class="note">Story writing is unavailable. You can still read matching entries and check their sources.</p>
      <article v-for="(hit, i) of reading.passages" :key="i" :style="{ '--i': i }">
        <p class="kicker">0{{ i + 1 }} &nbsp; / &nbsp; {{ hit.kind }}</p>
        <p :lang="hit.lang || undefined" class="passage">
          <template v-if="hit.kind === 'Photo caption'">
            <template v-for="(part, j) of captionParts(hit.text)" :key="j">
              <em v-if="j % 2">{{ part }}</em>
              <template v-else>{{ part }}</template>
            </template>
          </template>
          <template v-else>{{ hit.text }}</template>
        </p>
        <a v-if="hit.url" :href="hit.url" class="source" target="_blank" rel="noopener">
          {{ hit.title }} <Icon name="arrow-ne" :size="16" />
        </a>
        <span v-else class="source">{{ hit.title }}</span>
        <p v-if="hit.publisher && hit.title !== hit.publisher" class="publisher">{{ hit.publisher }}</p>
      </article>
      <div v-if="!reading.passages.length" class="empty">
        <p>No close matches for this question. Try a landmark or festival tradition.</p>
        <button v-for="p in related.slice(0, 2)" :key="p.name" type="button" @click="submit(p.q)">
          {{ p.q }} <Icon name="arrow-ne" :size="18" />
        </button>
      </div>

      <form @submit.prevent="submit()">
        <label for="another">Ask another question</label>
        <div>
          <input id="another" v-model="next" type="text" required autocomplete="off" placeholder="Ask about Camerino…" />
          <button type="submit" aria-label="Ask" :disabled="!next.trim()"><Icon name="arrow-right" :size="23" /></button>
        </div>
      </form>
      <AtlasCredits v-if="model" />
    </section>
  </main>
</template>

<style scoped>
.reading {
  --ink: #102a3c;
  --cream: #fcf8ee;
  --serif: 'Cormorant Garamond Variable', Georgia, serif;
  display: grid; grid-template-columns: 44% 1fr; min-height: 100dvh;
  background: var(--cream); color: var(--ink);
}
.cover {
  position: sticky; top: 0; height: 100dvh; isolation: isolate; overflow: hidden;
  display: flex; flex-direction: column; justify-content: space-between;
  padding: clamp(26px,3.8vw,80px) clamp(26px,4vw,86px) max(7vh, 40px);
  background: var(--ink); color: var(--cream);
}
.cover img, .cover::after { position: absolute; inset: 0; width: 100%; height: 100%; z-index: -1 }
.cover picture { position: absolute; inset: 0; z-index: -1 }
.cover img { object-fit: cover; animation: pull-out 2.2s var(--ease-out-expo) both }
.cover::after { content: ''; background: linear-gradient(#031b35af, #031b3511 31%, #061f32eb 98%) }
header, .back, .kicker, .source, form div, .empty button { display: flex; align-items: center }
header { gap: 12px; justify-content: space-between; margin-bottom: 48px }
.back { gap: 7px; padding: 11px 16px; border: 1px solid #fff9; border-radius: 80px; font-size: 15px; font-weight: 500 }
.back:hover { background: #fff3 }
.kicker { font: 600 12px/1.3 var(--font-sans); color: #825221; text-transform: uppercase; letter-spacing: .16em; gap: 10px }
.cover .kicker { color: #ffda97; margin-bottom: 18px }
h1, h2 { font: 550 clamp(42px,4.7vw,94px)/.99 var(--serif); letter-spacing: -.042em; text-wrap: balance }
h1 { overflow-wrap: anywhere; max-height: 48dvh; overflow-y: auto; padding-bottom: .12em; outline: none }
.credit { text-decoration: underline; font-size: 13px }
section { margin: auto; padding: clamp(50px,7vw,132px) 7vw; width: 100%; min-width: 0; max-width: 1060px }
h2 { font-size: clamp(46px,4vw,78px); margin-bottom: .3em }
h2 i { color: #a05224 }
.note, .publisher { font-size: 15px; color: #4a5861; line-height: 1.6 }
article, .empty, form { margin-top: 30px; border-top: 1px solid #b5ae9e; padding-top: 28px }
article { animation: rise .75s var(--ease-out-expo) calc(90ms + var(--i) * 80ms) backwards }
.passage, .empty p { margin: 14px 0 16px; font-size: clamp(18px,1.4vw,23px); line-height: 1.55; overflow-wrap: anywhere; text-wrap: pretty }
.source, .empty button { font-size: 15px; font-weight: 600; gap: 5px; width: fit-content; text-align: left; overflow-wrap: anywhere }
.source :deep(svg), .empty :deep(svg) { flex-shrink: 0 }
a.source, .empty button { text-decoration: underline; text-underline-offset: 3px }
a.source:hover, .empty button:hover { color: #945122 }
.empty button { padding: 10px 0 }
.publisher { margin-top: 5px; font-size: 14px }
form label { display: block; font-size: 16px; font-weight: 600; margin-bottom: 12px }
form div { padding: 6px 6px 6px 20px; border: 1px solid #b5ae9e; background: white; border-radius: 90px; gap: 10px }
form div:focus-within { outline: 2px solid #825221 }
form input { min-width: 0; flex: 1; background: transparent; outline: none; font-size: 17px }
form button { display: grid; place-items: center; width: 46px; height: 46px; border-radius: 50%; background: var(--ink); color: white }
form button:disabled { background: #ffd482; color: var(--ink) }
@keyframes pull-out { from { transform: scale(1.09) } }
@media (max-width: 830px) {
  .reading { display: block }
  .cover { height: auto; position: relative; min-height: 43svh; padding: max(22px,env(safe-area-inset-top)) 6vw 32px }
  .cover :deep(.wordmark) { font-size: clamp(19px,5vw,25px) }
  .back { font-size: 14px; padding: 10px 13px }
  section { padding: 38px 6vw max(52px,env(safe-area-inset-bottom)) }
  h1 { font-size: clamp(37px,9vw,66px); max-height: none }
  h2 { font-size: clamp(38px,9vw,54px) }
  .cover .kicker { margin-bottom: 13px }
}
@media (max-width: 380px) {
  .back { font-size: 13px; padding: 9px 10px; white-space: nowrap }
  .cover :deep(.wordmark img) { display: none }
}
</style>
