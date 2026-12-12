import { reactive } from 'vue'
import type { Mode, Nearby, Place, Section } from './types'
import * as api from './api'
import { nearbyLandmark, searchArchive, savedOnly, type Reading } from './archive'
import { isAnswered } from './ui'

export type Stamp = { key: string; name: string; date: string; missions: string[] }

function load<T>(k: string, fallback: T): T {
  try {
    const v = localStorage.getItem(k)
    return v ? (JSON.parse(v) as T) : fallback
  } catch {
    return fallback
  }
}
function save(k: string, v: unknown) {
  try {
    localStorage.setItem(k, JSON.stringify(v))
  } catch {
    /* localStorage non disponibile */
  }
}

function loadMode(): Mode {
  if (savedOnly) return 'adult'
  const q = new URLSearchParams(location.search).get('mode')
  if (q === 'kids' || q === 'adult') return q
  try {
    return localStorage.getItem('camerino-mode') === 'kids' ? 'kids' : 'adult'
  } catch {
    return 'adult'
  }
}

export const store = reactive({
  mode: loadMode() as Mode,
  stamps: load<Stamp[]>('camerino-stamps', []),
  toast: null as string | null,
  storyId: null as string | null,
  reading: null as Reading | null,
  searchingArchive: false,
  place: null as Place,
  nearby: [] as Nearby[],
  sections: [] as Section[],
  starting: false, // richiesta start in corso
  startingQuestion: null as string | null, // domanda della richiesta start in corso (null = "cosa posso fare qui?")
  // nessuna fonte verificata risponde: popup che chiede un'altra domanda
  noAnswer: null as { question: string | null; suggestions: string[] } | null,
  pendingQuestion: null as string | null, // domanda in attesa di risposta (mostra lo scheletro)
  error: null as string | null,
  retry: null as (() => void) | null,
})

let toastTimer: ReturnType<typeof setTimeout> | undefined
export function showToast(msg: string) {
  store.toast = msg
  clearTimeout(toastTimer)
  toastTimer = setTimeout(() => (store.toast = null), 3500)
}

export function setMode(m: Mode) {
  store.mode = m
  const url = new URL(location.href)
  if (url.searchParams.has('mode') && url.searchParams.get('mode') !== m) {
    url.searchParams.set('mode', m)
    history.replaceState(history.state, '', url)
  }
  try {
    localStorage.setItem('camerino-mode', m)
  } catch {
    /* ignora */
  }
}

const placeKey = () => store.place?.name.trim().toLowerCase() ?? null

function addStamp() {
  const key = placeKey()
  if (!key || store.stamps.some((s) => s.key === key)) return
  store.stamps.push({ key, name: store.place!.name, date: new Date().toISOString(), missions: [] })
  save('camerino-stamps', store.stamps)
  showToast(`New stamp: ${store.place!.name}`)
}

export function missionDone(text: string) {
  return store.stamps.some((s) => s.missions.includes(text))
}

export function completeMission(text: string) {
  if (missionDone(text)) return
  if (!placeKey()) return
  addStamp()
  const st = store.stamps.find((s) => s.key === placeKey())
  if (!st) return
  st.missions.push(text)
  save('camerino-stamps', store.stamps)
}

function fail(e: unknown, retry: () => void) {
  store.error = e instanceof Error ? e.message : 'Something went wrong.'
  store.retry = retry
}

export function dismissError() {
  store.error = null
  store.retry = null
}

type StartParams = { question?: string; lat?: number; lon?: number }
let lastCoords: { lat?: number; lon?: number } = {}

// End outstanding work when a reader leaves, even when the next search
// returns the same story ID. Demo responses also obey this session boundary.
let session = new AbortController()

async function openArchive(p: StartParams, signal: AbortSignal) {
  const nearby = p.question ? undefined : nearbyLandmark(p.lat, p.lon)
  const question = p.question || nearby
  if (!question) {
    fail(new Error('Location stories are unavailable here. Try a question about Camerino.'), () => start(p))
    return
  }
  store.searchingArchive = true
  try {
    const passages = await searchArchive(question, signal)
    if (!signal.aborted) store.reading = { question, nearby, passages }
  } catch {
    if (signal.aborted) return
    const message = savedOnly ? 'The saved notes could not load. Try again.'
      : 'The guide and archive are unavailable. Try again in a moment.'
    fail(new Error(message), () => start(p))
  }
}

export async function start(p: StartParams) {
  if (store.starting) return
  const { signal } = session
  const body = { ...p, mode: store.mode }
  dismissError()
  store.noAnswer = null
  store.starting = true
  store.startingQuestion = p.question ?? null
  lastCoords = { lat: p.lat, lon: p.lon }
  try {
    if (savedOnly) return await openArchive(p, signal)
    const r = await api.startStory(body, signal)
    if (signal.aborted) return
    if (!isAnswered(r.section)) {
      store.noAnswer = { question: p.question ?? null, suggestions: r.section.suggested_questions }
      return
    }
    store.reading = null
    store.storyId = r.story_id
    store.place = r.place
    store.nearby = r.nearby
    store.sections = [r.section]
    if (store.mode === 'kids') addStamp()
    history.replaceState(null, '', `?story=${r.story_id}`)
  } catch (e) {
    if (signal.aborted) return
    // Preserve the story API's normal no-answer and kids-only source rules.
    if (e instanceof api.StoryUnavailable && body.mode === 'adult') {
      return await openArchive(p, signal)
    }
    fail(e, () => start(p))
  } finally {
    if (!signal.aborted) {
      store.searchingArchive = false
      store.starting = false
    }
  }
}

export async function ask(question: string) {
  if (!store.storyId || store.pendingQuestion) return
  dismissError()
  const { signal } = session
  store.pendingQuestion = question
  try {
    const r = await api.ask(store.storyId, question, store.mode, signal)
    if (signal.aborted) return
    if (isAnswered(r.section)) store.sections.push(r.section)
    else store.noAnswer = { question, suggestions: r.section.suggested_questions }
  } catch (e) {
    if (!signal.aborted) fail(e, () => ask(question))
  } finally {
    if (!signal.aborted) store.pendingQuestion = null
  }
}

// Ricarica una storia da ?story=<id>
export async function restore(id: string) {
  if (savedOnly) {
    history.replaceState(null, '', location.pathname + location.hash)
    return
  }
  const { signal } = session
  store.starting = true
  try {
    const r = await api.getStory(id, signal)
    if (signal.aborted) return
    store.reading = null
    store.storyId = r.story_id
    store.place = r.place
    store.nearby = r.nearby
    // i "non lo so" non si mostrano (all'epoca era comparso il popup)
    const answered = r.sections.filter(isAnswered)
    store.sections = answered.length ? answered : r.sections
    if (r.mode) setMode(r.mode)
  } catch {
    if (!signal.aborted) history.replaceState(null, '', location.pathname) // storia non trovata: torna alla partenza
  } finally {
    if (!signal.aborted) store.starting = false
  }
}

// Dal popup "non lo so": nuova domanda nella storia aperta, oppure nuova partenza (stessa posizione)
export function askInstead(question: string) {
  store.noAnswer = null
  if (store.storyId) ask(question)
  else start({ question, ...lastCoords })
}

export function cancelSearch() {
  session.abort()
  session = new AbortController()
  store.starting = false
  store.searchingArchive = false
  if (new URLSearchParams(location.search).has('story')) history.replaceState(null, '', location.pathname)
}

export function reset() {
  cancelSearch()
  lastCoords = {}
  store.startingQuestion = null
  store.storyId = null
  store.reading = null
  store.place = null
  store.nearby = []
  store.sections = []
  store.pendingQuestion = null
  store.noAnswer = null
  dismissError()
  history.replaceState(null, '', location.pathname)
  window.scrollTo(0, 0)
}
