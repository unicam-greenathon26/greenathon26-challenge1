import { ref, onBeforeUnmount } from 'vue'
import { selected } from './landscape'

// The text, lanterns and sound all follow the visible sky. Only change
// them once the new painting is ready, even if requests finish out of order.
export function useVista() {
  const wanted = ref(new Set([selected.value]))
  const ready = new Set<number>()
  const pending = ref(-1)
  const previous = ref(-1)
  const failed = ref(-1)

  function choose(index: number) {
    failed.value = -1
    if (ready.has(index)) {
      // Publish the picture before clearing busy. Synchronous sound watchers
      // must never see the previous picture as a newly completed request.
      if (index !== selected.value) {
        previous.value = selected.value
        selected.value = index
      }
      pending.value = -1
    } else {
      pending.value = index
      wanted.value.add(index)
    }
  }

  async function loaded(event: Event, index: number) {
    const img = event.target as HTMLImageElement
    try {
      await img.decode()
    } catch {
      if (!img.naturalWidth) return unavailable(index)
    }
    ready.add(index)
    if (index === pending.value) choose(index)
  }

  function unavailable(index: number) {
    wanted.value.delete(index)
    if (index === pending.value || index === selected.value && pending.value < 0) {
      failed.value = index
      pending.value = -1
    }
  }

  onBeforeUnmount(() => { pending.value = -1 })
  return { wanted, pending, previous, failed, choose, loaded, unavailable }
}
