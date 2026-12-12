import type { Mode, Section, StartResponse, StoryResponse } from './types'
import startMock from './mocks/start.json'
import askMock from './mocks/ask.json'

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'
let mockAskCount = 0
const sleep =(ms: number) => new Promise((r) => setTimeout(r, ms))

export class StoryUnavailable extends Error {
  constructor() {
    super('Story writing is unavailable right now. Try again in a moment.')
  }
}

async function call<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const res = await fetch(path, {
    signal,
    method: body === undefined ? 'GET' : 'POST',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!res.ok) {
    // The upstream error body can contain provider diagnostics.
    if ([502, 503, 504].includes(res.status)) throw new StoryUnavailable()
    if (res.status === 429) throw new Error('The guide is busy. Please try again in a moment.')
    if (res.status === 422) throw new Error('Please check your question and try again.')
    throw new Error('The guide could not open this story. Please try again.')
  }
  return res.json()
}

// Mock: in kids aggiunge una missione di esempio ricavata dal testo delle card
function withMission(section: Section, mode: Mode | undefined): Section {
  if (mode !== 'kids') return section
  const body = section.cards.map((c) => c.body).join(' ')
  section.mission = /torrion|mastio/i.test(body)
    ? 'Cerca i due torrioni cilindrici della Rocca: riesci a contarli tutti e due?'
    : 'Guardati intorno e trova un dettaglio che ti sembra molto antico: cosa ti racconta?'
  return section
}

// Mock: le 3 foto in public/demo fanno da galleria di sfondo
const DEMO = ['678383f111457f272ae6caceb79fb6da4759c7a8', '134e94303d02d6d24a07211262815894f8ff9119', 'e43c75e2232290730e30c35b352af5a1d37fd4db']
function withImages(section: Section): Section {
  if (!section.image) return section
  const extra = DEMO.map((h) => `/demo/${h}.jpg`).filter((u) => u !== section.image!.url)
  section.images = [section.image, ...extra.slice(0, 2).map((url) => ({ ...section.image!, url }))]
  return section
}

// Mock: ask.json è un array di risposte vere, a ogni domanda ne usa una diversa, in giro.
// Domande "impossibili" (meteo, bitcoin…) danno una sezione senza risposta per provare il popup.
function mockAnswer(question: string): Section {
  if (/bitcoin|weather|meteo|stock|borsa/i.test(question)) {
    return {
      id: 'sec-none',
      question,
      image: null,
      images: [],
      cards: [{ position: 'left', kind: 'info', title: 'I’m not sure', body: 'No verified source covers this.', source_ids: [] }],
      suggested_questions: ['What is the Corsa alla Spada?', 'Who were the da Varano?', 'What can I visit in Camerino?'],
      sources: [],
      answered: false,
    }
  }
  const section = structuredClone(askMock[mockAskCount++ % askMock.length].section) as Section
  section.id = 'sec-' + Math.random().toString(36).slice(2, 8)
  section.question = question
  section.answered = true
  return withImages(section)
}

export async function startStory(p: {
  question?: string
  text?: string
  lat?: number
  lon?: number
  mode?: Mode
}, signal?: AbortSignal): Promise<StartResponse> {
  if (USE_MOCK) {
    await sleep(1500)
    const r = structuredClone(startMock) as StartResponse
    r.mode = p.mode ?? 'adult'
    if (p.question) {
      r.section = mockAnswer(p.question)
      if (p.lat == null) r.place = null
    } else withImages(r.section)
    withMission(r.section, p.mode)
    return r
  }
  return call('/api/story/start', p, signal)
}

export async function ask(storyId: string, question: string, mode: Mode, signal?: AbortSignal): Promise<{ section: Section }> {
  if (USE_MOCK) {
    await sleep(1500)
    // ask.json è un array di risposte vere: a ogni domanda ne usa una diversa, in giro
    return { section: withMission(mockAnswer(question), mode) }
  }
  return call(`/api/story/${storyId}/ask`, { question, mode }, signal)
}

export async function getStory(storyId: string, signal?: AbortSignal): Promise<StoryResponse> {
  if (USE_MOCK) {
    await sleep(500)
    const s = structuredClone(startMock) as StartResponse
    return { story_id: s.story_id, place: s.place, nearby: s.nearby, sections: [s.section] }
  }
  return call(`/api/story/${storyId}`, undefined, signal)
}
