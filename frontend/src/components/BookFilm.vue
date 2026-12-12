<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

const picture = ref<HTMLElement>()
const nearby = ref(false)

const approach = new IntersectionObserver(entries => {
  if (entries.some(entry => entry.isIntersecting)) {
    nearby.value = true
    approach.disconnect()
  }
}, { rootMargin: '280px 0px' })

onMounted(() => approach.observe(picture.value!))
onBeforeUnmount(() => approach.disconnect())
</script>

<template>
  <div ref="picture" class="book">
    <img v-if="nearby" src="/panorama/book-open.webp" alt="Pip the owl with a pop-up book of Camerino." width="1280" height="768">
  </div>
</template>

<style scoped>
.book { position: relative; aspect-ratio: 5 / 3; background: #0a283c }
img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 54% 50% }
.book::after {
  content: ''; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, var(--dusk), #0c273acc 7%, transparent 23%);
}
@media (max-width: 900px) {
  .book::after { background: linear-gradient(0deg, var(--dusk), transparent 16%) }
}
</style>
