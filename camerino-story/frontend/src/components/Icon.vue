<script setup lang="ts">
// Set di icone disegnate a mano: tratto 1.75, angoli arrotondati, griglia 24.
const props = defineProps<{ name: string; size?: number; stroke?: number }>()

const P: Record<string, string> = {
  gamepad: '<path d="M7.3 5.5h9.4c2.8 0 4 2.8 4.7 6.7.7 4.1.5 6.3-1.5 6.3-1.6 0-3.1-3.2-4.9-3.2H9c-1.8 0-3.3 3.2-4.9 3.2-2 0-2.2-2.2-1.5-6.3.7-3.9 1.9-6.7 4.7-6.7Z"/><path d="M5.7 10.6h4m-2-2v4M15 11.6h.1m2.5-2.3h.1"/>',
  dice: '<rect x="3.5" y="3.5" width="17" height="17" rx="4" transform="rotate(-12 12 12)"/><path d="M7.5 9h.1m6.9-1.5h.1M12 12h.1m-2.6 4.5h.1m6.9-1.5h.1" stroke-width="2.7"/>',
  'arrow-down': '<path d="M12 3v18m-7-7 7 7 7-7"/>',
  'arrow-ne': '<path d="M5 19 19 5M6 5h13v13"/>',
  'arrow-left': '<path d="M20 12H4m7-7-7 7 7 7"/>',
  'spark': '<path d="M10 3c1.2 6.9 2.1 8 8.5 9.5C12 14 11.2 15 10 22c-1.1-7-2.2-8-8.5-9.5C7.8 11 8.9 10 10 3Z"/><path d="M19 1v6m-3-3h6"/>',
  sun: '<circle cx="12" cy="12" r="4.3"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4.2 4.2l2.2 2.2m11.2 11.2 2.2 2.2m0-15.6-2.2 2.2M6.4 17.6l-2.2 2.2"/>',
  sunset: '<path d="M2 16h20M5 20h14M7 16a5 5 0 0 1 10 0M12 3v4M3 7l2.5 2.5M21 7l-2.5 2.5"/>',
  moon: '<path d="M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z"/><path d="M18 3v5m-2.5-2.5h5"/>',
  muted: '<path d="M3 9h4l5-4v14l-5-4H3zM16.5 9.5l5 5m0-5-5 5"/>',
  speaker: '<path d="M3 9h4l5-4v14l-5-4H3zM16 8.5a5 5 0 0 1 0 7m2.8-9.8a9 9 0 0 1 0 12.6"/>',
  pause: '<path d="M8 5v14m8-14v14" stroke-width="3"/>',
  replay: '<path d="M4.3 7.8a8.6 8.6 0 1 1-.2 8M4 3v5.5h5.5" />',
  play: '<path d="m6 4 13 8-13 8z" fill="currentColor"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/>',
  locate: '<path d="M3.5 11.2 20 4l-7.2 16.5-2-7.3z"/>',
  'arrow-up': '<path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/>',
  'arrow-right': '<path d="M5 12h14M13 5.5 19.5 12 13 18.5"/>',
  'chevron-left': '<path d="M15 5.5 8.5 12l6.5 6.5"/>',
  'chevron-right': '<path d="m9 5.5 6.5 6.5L9 18.5"/>',
  share: '<path d="M12 15V3.5M7.5 8 12 3.5 16.5 8"/><path d="M6 11.5H5a1.5 1.5 0 0 0-1.5 1.5v6A1.5 1.5 0 0 0 5 20.5h14a1.5 1.5 0 0 0 1.5-1.5v-6A1.5 1.5 0 0 0 19 11.5h-1"/>',
  directions: '<path d="M10.6 2.9a2 2 0 0 1 2.8 0l7.7 7.7a2 2 0 0 1 0 2.8l-7.7 7.7a2 2 0 0 1-2.8 0l-7.7-7.7a2 2 0 0 1 0-2.8z"/><path d="M9 14v-2a1.5 1.5 0 0 1 1.5-1.5H15M13 8.5l2 2-2 2"/>',
  chat: '<path d="M20.5 12a8.5 8.5 0 0 1-12.4 7.6L3.5 20.5l1-4.4A8.5 8.5 0 1 1 20.5 12z"/>',
  book: '<path d="M12 6.5C10.4 5 8 4.5 3.5 4.5v14c4.5 0 6.9.5 8.5 2 1.6-1.5 4-2 8.5-2v-14c-4.5 0-6.9.5-8.5 2z"/><path d="M12 6.5v14"/>',
  eye: '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
  walk: '<circle cx="13.5" cy="4.5" r="1.8"/><path d="m9 21 2.2-6.5L14 17v4M7.5 11.5 10 8h4l2.5 3.5 2 1M10 8l1.2 6.5"/>',
  bulb: '<path d="M9 18h6M10 21.5h4M12 2.5a6.5 6.5 0 0 0-3.8 11.8c.5.4.8 1 .8 1.6V16h6v-.1c0-.6.3-1.2.8-1.6A6.5 6.5 0 0 0 12 2.5z"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.6v.1"/>',
  pin: '<path d="M12 21.5s-7.5-6.4-7.5-12a7.5 7.5 0 0 1 15 0c0 5.6-7.5 12-7.5 12z"/><circle cx="12" cy="9.5" r="2.5"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  check: '<path d="m4.5 12.5 5 5 10-11"/>',
  verified: '<path d="M12 2.8 19.5 6v5.6c0 4.6-3.2 8.3-7.5 9.6-4.3-1.3-7.5-5-7.5-9.6V6z"/><path d="m8.6 12 2.4 2.4 4.4-4.7"/>',
  external: '<path d="M14 4.5h5.5V10M19.5 4.5l-8 8M10 5.5H6A1.5 1.5 0 0 0 4.5 7v11A1.5 1.5 0 0 0 6 19.5h11a1.5 1.5 0 0 0 1.5-1.5v-4"/>',
  castle: '<path d="M4 21V9.5h2.5V12h2.5V9.5h2V12H13.5V9.5H16V12h2.5V9.5H20V21z"/><path d="M10 21v-4a2 2 0 0 1 4 0v4M6.5 9.5V5h3v4.5M14.5 9.5V5h3v4.5"/>',
  square: '<path d="M3.5 20.5h17M5.5 20.5v-9h13v9M4 11.5 12 5l8 6.5M9.5 20.5v-4.5h5v4.5"/>',
  flag: '<path d="M5 21.5V3.5M5 4.5h12l-2.5 4 2.5 4H5"/>',
  crown: '<path d="M3.5 8.5 7.5 12 12 5.5l4.5 6.5 4-3.5-1.5 10h-14z"/><path d="M5.5 21h13"/>',
  food: '<path d="M6.5 3v8M4 3v5.5a2.5 2.5 0 0 0 5 0V3M6.5 11v10.5M17.5 21.5V3c-2.2 1-3.5 3.6-3.5 7v3.5h3.5"/>',
  cup: '<path d="M4.5 8.5h12v5a5 5 0 0 1-5 5h-2a5 5 0 0 1-5-5zM16.5 10h1.5a2.5 2.5 0 0 1 0 5h-1.5M8 2.5v2.5M12 2.5v2.5"/>',
  church: '<path d="M12 2.5v4M10.5 4h3M7 21.5v-8l5-4.5 5 4.5v8M3.5 21.5v-5l3.5-3M20.5 21.5v-5l-3.5-3M2.5 21.5h19M10.5 21.5v-3.5a1.5 1.5 0 0 1 3 0v3.5"/>',
  museum: '<path d="M3 9.5 12 4l9 5.5M4.5 20h15M6 10.5V18M10 10.5V18M14 10.5V18M18 10.5V18M3 21.5h18"/>',
  tree: '<path d="M12 21.5v-5M12 2.5 6 10h3l-4 5.5h14L15 10h3z"/>',
  bed: '<path d="M2.5 19V6.5M2.5 15.5h19V19M21.5 15.5V12a3 3 0 0 0-3-3h-8v6.5"/><circle cx="6.5" cy="11.5" r="2"/>',
  bag: '<path d="M5.5 7.5h13l-1 13.5h-11zM9 10V6a3 3 0 0 1 6 0v4"/>',
  star: '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9z"/>',
  target: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r=".6"/>',
  stamps: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="m8.5 12.5 2.3 2.3 4.7-5.3"/>',
  refresh: '<path d="M20 11.5A8 8 0 0 0 5.6 7M4 12.5A8 8 0 0 0 18.4 17M5 3.5V7.5h4M19 20.5v-4h-4"/>',
  kids: '<circle cx="12" cy="12" r="9"/><path d="M8.5 14.5a4.5 4.5 0 0 0 7 0M9 9.5v.5M15 9.5v.5"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
}
</script>

<template>
  <svg
    :width="props.size ?? 20"
    :height="props.size ?? 20"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    :stroke-width="props.stroke ?? 1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    class="shrink-0"
    v-html="P[props.name] ?? P.info"
  />
</template>
