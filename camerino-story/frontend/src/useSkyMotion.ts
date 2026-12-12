import { onBeforeUnmount, onMounted, ref, watch, type Ref } from 'vue'
import { allowMotionClip, paused, selected, skies, reducedMotion, reducedData, connection } from './landscape'

export function useSkyMotion(visible: Ref<boolean>) {
  const clouds = ref(false)
  const swifts = ref(false)
  const butterfly = ref(false)
  const moving = ref(false)

  function update() {
    moving.value = visible.value && !document.hidden && allowMotionClip()
    // Keep a loaded animation in place during a pause, but skip downloads
    // altogether when a tab opens on a still view or away from the sky.
    if (!moving.value) return
    clouds.value = true
    const sky = skies[selected.value]?.id
    if (sky !== 'night') swifts.value = true
    if (sky === 'day') butterfly.value = true
  }

  watch([visible, paused, selected], update)
  onMounted(() => {
    for (const pref of [reducedMotion, reducedData, connection]) pref?.addEventListener?.('change', update)
    document.addEventListener('visibilitychange', update)
    update()
  })
  onBeforeUnmount(() => {
    for (const pref of [reducedMotion, reducedData, connection]) pref?.removeEventListener?.('change', update)
    document.removeEventListener('visibilitychange', update)
  })
  return { clouds, swifts, butterfly, moving }
}
