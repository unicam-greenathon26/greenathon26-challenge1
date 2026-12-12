import { onBeforeUnmount, onMounted, ref, type Ref } from 'vue'

// Start a download once the reader approaches the section. Native lazy
// loading can start several screens away, even on metered connections.
export function useApproach(target: Readonly<Ref<HTMLElement | null | undefined>>, margin: number) {
  const near = ref(false)
  const observer = new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) {
      near.value = true
      observer.disconnect()
    }
  }, { rootMargin: margin + 'px 0px' })
  onMounted(() => { if (target.value) observer.observe(target.value) })
  onBeforeUnmount(() => observer.disconnect())
  return near
}
