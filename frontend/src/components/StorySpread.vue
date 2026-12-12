<script setup lang="ts">
import type { Image } from '../types'
import BackdropCarousel from './BackdropCarousel.vue'

defineProps<{ images: Image[] }>()
</script>

<template>
  <section class="spread">
    <div class="cover">
      <BackdropCarousel :images="images" />
      <header class="rise">
        <slot name="heading" />
      </header>
    </div>
    <div class="reading">
      <slot />
    </div>
  </section>
</template>

<style scoped>
.spread {
  display: grid; grid-template-columns: minmax(0, var(--cover-width)) minmax(0, 1fr);
  min-height: 100dvh; color: #102a3c; background: #fcf8ee;
}
.cover {
  position: sticky; top: 0; height: 100dvh;
  display: flex; flex-direction: column; justify-content: flex-end;
  padding: 104px var(--book-pad) calc(76px + var(--book-pad)); color: #fffbf1;
}
header {
  position: relative; overflow-wrap: anywhere;
  overflow-y: auto; scrollbar-width: thin; max-height: 100%;
  text-shadow: 0 2px 20px #02132240; padding-bottom: 5px;
}
header :deep(h1), header :deep(h2) {
  font: 550 clamp(46px,4.7vw,98px)/.99 'Cormorant Garamond Variable', Georgia, serif;
  letter-spacing: -.042em; text-wrap: balance; padding-bottom: .09em;
}
header :deep(.long) { font-size: clamp(32px,3.2vw,68px) }
.reading {
  width: 100%; max-width: 1030px; margin: auto;
  padding: clamp(56px,6.4vw,112px) clamp(36px,6vw,108px) max(144px,9vw);
  min-width: 0; overflow-wrap: anywhere;
}
.spread + .spread .reading { border-top: 1px solid #b5ae9e }
@media (max-width: 860px) {
  .spread { display: block }
  .cover { position: relative; min-height: clamp(370px,54svh,570px); height: auto; padding-block: 105px 86px }
  header { max-height: 54svh }
  header :deep(h1), header :deep(h2) { font-size: clamp(41px,8.5vw,71px) }
  header :deep(.long) { font-size: clamp(31px,6.8vw,52px) }
  .reading { padding: clamp(36px,7vw,64px) var(--book-pad) 119px }
}
@media (max-height: 525px) and (min-width: 861px) {
  .cover { padding-block: 72px 77px }
  header :deep(h1), header :deep(h2) { font-size: 34px }
}
</style>
