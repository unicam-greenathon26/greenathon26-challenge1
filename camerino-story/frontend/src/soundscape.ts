import { onBeforeUnmount, ref, watch, type Ref } from 'vue'
import { showToast } from './store'

type Voice = { name: string; source: AudioBufferSourceNode; gain: GainNode }

// Each landscape owns its audio. Create the context in the click handler and
// always discard late decodes if the sky, visibility or consent has changed.
export function useSoundscape(sky: () => string | undefined, inView: Ref<boolean>) {
  const enabled = ref(false)
  const loading = ref(false)
  const hidden = ref(document.hidden)
  const buffers = new Map<string, Promise<AudioBuffer>>()
  let context: AudioContext | undefined
  const voices = new Set<Voice>()
  let current: Voice | undefined
  let request = 0
  let release: ReturnType<typeof setTimeout> | undefined

  function stop({ source, gain }: Voice, fade: number) {
    const now = source.context.currentTime
    const level = gain.gain.value
    gain.gain.cancelScheduledValues(now)
    gain.gain.setValueAtTime(level, now)
    gain.gain.linearRampToValueAtTime(0, now + fade)
    source.stop(now + fade)
  }

  async function decode(audio: AudioContext, name: string) {
    const response = await fetch(import.meta.env.BASE_URL + 'panorama/' + name + '.mp3')
    if (!response.ok) throw new Error('Missing soundscape')
    return audio.decodeAudioData(await response.arrayBuffer())
  }

  async function mix() {
    const id = ++request
    clearTimeout(release)
    if (!enabled.value || !inView.value || hidden.value) {
      loading.value = false
      // A sky change can still be fading out when the listener presses mute.
      for (const voice of voices) stop(voice, .18)
      current = undefined
      if (!enabled.value && context) {
        release = setTimeout(() => {
          void context?.close()
          context = undefined
          voices.clear()
        }, 220)
      }
      return
    }
    const name = sky()
    if (current && (!name || name === current.name)) {
      loading.value = false
      return
    }
    loading.value = true
    try {
      const audio = context ??= new AudioContext()
      await audio.resume()
      // Unlock sound during the tap even when the new painting is still
      // decoding. Wait for the selected picture before requesting audio.
      if (id !== request || !name) return
      if (!buffers.has(name)) buffers.set(name, decode(audio, name))
      const sound = await buffers.get(name)!
      if (id !== request) return
      const gain = audio.createGain()
      const source = audio.createBufferSource()
      source.buffer = sound
      source.loop = true
      source.connect(gain).connect(audio.destination)
      const voice = { name, source, gain }
      source.onended = () => { source.disconnect(); gain.disconnect(); voices.delete(voice) }
      const fade = current ? 1.15 : .45
      if (current) stop(current, fade)
      gain.gain.setValueAtTime(0, audio.currentTime)
      gain.gain.linearRampToValueAtTime(1, audio.currentTime + fade)
      source.start()
      current = voice
      voices.add(voice)
    } catch {
      if (name) buffers.delete(name)
      if (id !== request) return
      enabled.value = false
      showToast('Sound is unavailable. Try again in a moment.')
    } finally {
      if (id === request && name) loading.value = false
    }
  }

  const update = () => { hidden.value = document.hidden }
  document.addEventListener('visibilitychange', update)
  watch([enabled, sky, inView, hidden], mix, { flush: 'sync' })
  onBeforeUnmount(() => {
    request++
    clearTimeout(release)
    document.removeEventListener('visibilitychange', update)
    void context?.close()
    buffers.clear()
  })
  return { enabled, loading }
}
