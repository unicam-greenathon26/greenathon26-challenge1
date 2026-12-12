import { computed, ref, watch } from 'vue'

export const skies = [
  { id: 'day', name: 'Morning', icon: 'sun' },
  { id: 'sunset', name: 'Sunset', icon: 'sunset' },
  { id: 'night', name: 'Night', icon: 'moon' },
]
export const selected = ref(1)
export const paused = ref(false)
export const skyImage = (id: string) => import.meta.env.BASE_URL + 'panorama/' + id + '.webp'
export const backdrop = computed(() => skyImage(skies[selected.value]!.id))

// Keep the light and motion choice for this tab, including after a cancelled
// question. Audio is opt-in on each visit and never stored here.
const key = 'camerino-landscape'
try {
  const [name, motion] = (sessionStorage.getItem(key) ?? '').split('/')
  const choice = skies.findIndex(sky => sky.id === name)
  if (choice >= 0) selected.value = choice
  paused.value = motion === 'paused'
} catch { /* The in-memory choice still works with storage disabled. */ }

watch([selected, paused], ([index, still]) => {
  try {
    sessionStorage.setItem(key, skies[index]!.id + '/' + (still ? 'paused' : 'playing'))
  } catch { /* Storage is optional. */ }
})


// Camera moves and the pop-up illustration both have still versions.
export const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)')
export const reducedData = matchMedia('(prefers-reduced-data: reduce)')
type Connection = Partial<EventTarget> & { saveData?: boolean; effectiveType?: string }
export const connection = (navigator as Navigator & { connection?: Connection }).connection

export function allowMotionClip() {
  return !paused.value && !reducedMotion.matches && !reducedData.matches
    && !connection?.saveData && !connection?.effectiveType?.endsWith('2g')
}
