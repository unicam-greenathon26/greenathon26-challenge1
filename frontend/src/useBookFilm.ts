import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { allowMotionClip, connection, paused, reducedData, reducedMotion } from './landscape'

// An explicit Play overrides the automatic motion limit for this illustration
// only. A pause chosen here survives a scroll away and back.
export function useBookFilm() {
  const film = ref<HTMLVideoElement>()
  const nearby = ref(false)
  const playing = ref(false)
  const finished = ref(false)
  const available = ref(true)
  const revealed = ref(false)
  const progress = ref(0)
  const cover = ref(allowMotionClip())
  const poster = computed(() => '/panorama/book-' + (cover.value ? 'closed' : 'open') + '.webp')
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
      video.src = '/panorama/' + (small ? 'book-small.mp4' : 'book.mp4')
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

  const approach = new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) {
      nearby.value = true
      approach.disconnect()
    }
  }, { rootMargin: '280px 0px' })

  const view = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio >= .7) inView = true
      if (!entry.isIntersecting) inView = false
    }
    void sync()
  }, { threshold: [0, .7] })

  watch(paused, preferences)
  onMounted(() => {
    const video = film.value!
    approach.observe(video)
    if (!video.canPlayType('video/mp4')) return failed()
    view.observe(video)
    document.addEventListener('visibilitychange', sync)
    reducedMotion.addEventListener('change', preferences)
    reducedData.addEventListener('change', preferences)
    connection?.addEventListener?.('change', preferences)
  })
  onBeforeUnmount(() => {
    approach.disconnect()
    view.disconnect()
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

  return { film, nearby, poster, available, revealed, playing, finished, progress,
    toggle, started, completed, updateTime, waiting, failed }
}
