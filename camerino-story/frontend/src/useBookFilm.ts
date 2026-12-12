import { computed, onBeforeUnmount, onMounted, ref, watch, type Ref } from 'vue'
import { allowMotionClip, connection, paused, reducedData, reducedMotion } from './landscape'

// An explicit Play overrides the automatic motion limit for this illustration
// only. A pause chosen here survives a scroll away and back.
export function useBookFilm(film: Ref<HTMLVideoElement | null>) {
  const nearby = ref(false)
  const playing = ref(false)
  const finished = ref(false)
  const available = ref(true)
  const revealed = ref(false)
  const progress = ref(0)
  const cover = ref(allowMotionClip())
  const poster = computed(() => import.meta.env.BASE_URL + 'panorama/book-' + (cover.value ? 'closed' : 'open') + '.webp')
  let intent: 'auto' | 'play' | 'pause' = 'auto'
  let inView = false
  let operation = 0
  let deadline: ReturnType<typeof setTimeout>

  function hold() {
    ++operation
    clearTimeout(deadline)
    playing.value = false
    film.value?.pause()
  }

  function still() {
    hold()
    intent = 'pause'
    cover.value = revealed.value = false
  }

  function failed() {
    still()
    available.value = false
  }

  function started() {
    if (!playing.value) return
    clearTimeout(deadline)
    revealed.value = true
  }

  function completed() {
    hold()
    intent = 'pause'
    finished.value = true
  }

  function updateTime() {
    const video = film.value
    if (video?.duration) progress.value = video.currentTime / video.duration
  }

  function waiting() {
    clearTimeout(deadline)
    if (playing.value) deadline = setTimeout(still, 4500)
  }

  async function sync() {
    const video = film.value
    const wants = intent === 'auto' ? allowMotionClip() : intent === 'play'
    if (!video || !available.value || !inView || document.hidden || !wants) {
      if (playing.value) hold()
      return
    }
    if (playing.value) return
    const turn = ++operation
    if (!video.src) {
      const small = video.clientWidth < 570 || connection?.effectiveType === '3g'
      video.src = import.meta.env.BASE_URL + 'panorama/' + (small ? 'book-small.mp4' : 'book.mp4')
      video.muted = true
    }
    if (finished.value) video.currentTime = 0
    finished.value = false
    playing.value = true
    waiting()
    try {
      await video.play()
    } catch {
      // Autoplay may be blocked in Low Power Mode. Keep a working Play
      // button and show the open book unless the file itself failed.
      if (turn === operation) still()
    }
  }

  function toggle() {
    inView = true
    intent = playing.value ? 'pause' : 'play'
    void sync()
  }

  function preferences() {
    if (intent === 'play' && !allowMotionClip()) intent = 'pause'
    if (!revealed.value) cover.value = intent === 'auto' && allowMotionClip()
    void sync()
  }

  // On a tall phone the entire picture can be visible *below* the map.
  // Wait for its centre to enter the reading area. An explicit play only
  // needs part of the picture in view. Measure only while the book is near.
  function position() {
    const rect = film.value?.getBoundingClientRect()
    if (!rect) return
    const centre = rect.top + rect.height / 2
    const showing = intent === 'play'
      ? rect.bottom > 0 && rect.top < innerHeight
      : centre > 0 && centre < innerHeight * .6
    if (showing === inView) return
    inView = showing
    void sync()
  }

  function leave() {
    window.removeEventListener('scroll', position)
    window.removeEventListener('resize', position)
    inView = false
    if (playing.value) hold()
  }

  const approach = new IntersectionObserver(entries => {
    if (!entries.at(-1)?.isIntersecting) return leave()
    nearby.value = true
    if (!available.value) return
    window.addEventListener('scroll', position, { passive: true })
    window.addEventListener('resize', position)
    position()
  }, { rootMargin: '280px 0px' })

  watch(paused, preferences)
  onMounted(() => {
    const video = film.value!
    approach.observe(video)
    if (!video.canPlayType('video/mp4')) return failed()
    document.addEventListener('visibilitychange', sync)
    reducedMotion.addEventListener('change', preferences)
    reducedData.addEventListener('change', preferences)
    connection?.addEventListener?.('change', preferences)
  })
  onBeforeUnmount(() => {
    approach.disconnect()
    leave()
    document.removeEventListener('visibilitychange', sync)
    reducedMotion.removeEventListener('change', preferences)
    reducedData.removeEventListener('change', preferences)
    connection?.removeEventListener?.('change', preferences)
    hold()
    if (film.value?.src) {
      film.value.removeAttribute('src')
      film.value.load()
    }
  })

  return { nearby, poster, available, revealed, playing, finished, progress,
    toggle, started, completed, updateTime, waiting, failed }
}
