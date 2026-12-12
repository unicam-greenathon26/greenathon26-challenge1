<template>
  <a class="wordmark" href="./" aria-label="Camerino Story home">
    <img src="/camerino.svg" alt="" width="47" height="44" />
    <span>Camerino <i>Story</i></span>
  </a>
</template>

<style scoped>
.wordmark {
  display: inline-flex;
  align-items: center;
  gap: .42em;
  white-space: nowrap;
  font: 600 clamp(24px, 2.05vw, 36px)/1 'Cormorant Garamond Variable', Georgia, serif;
  letter-spacing: -.045em;
}
.wordmark img { width: 1.58em; height: auto }
.wordmark i { font-weight: 500 }
</style>
