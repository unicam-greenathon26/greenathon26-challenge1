// The same Heritage RAG search used by the street walk. Reading a passage
// does not create an AI story, a shareable story ID or a mission.
export const savedOnly = import.meta.env.MODE === 'pages'

type SearchHit = {
  source_title?: string
  publisher?: string
  url?: string
  text?: string
  lang?: string
  epistemic?: string[]
  scores?: { rerank?: number }
}

export type Passage = {
  title: string
  publisher: string
  kind: string
  url?: string
  text: string
  lang: string
}

export type Reading = {
  question: string
  nearby?: string
  passages: Passage[]
}

export async function searchArchive(question: string, signal: AbortSignal): Promise<Passage[]> {
  if (savedOnly) {
    // Shared with the two standalone pages. Load the collection only on demand.
    const path = import.meta.env.BASE_URL + 'guide/notes.js'
    const notes = await import(/* @vite-ignore */ path)
    signal.throwIfAborted()
    return notes.lookup(question)
  }
  const params = new URLSearchParams({ q: question, collection: 'knowledge', k: '10' })
  const response = await fetch('/api/search?' + params, { signal: AbortSignal.any([signal, AbortSignal.timeout(20000)]) })
  if (!response.ok) throw new Error('The local archive is unavailable.')
  const { hits } = await response.json() as { hits: SearchHit[] }
  if (!Array.isArray(hits)) throw new Error('The archive returned an unreadable response.')
  const seen = new Set<string>()
  const results: Passage[] = []
  for (const hit of hits) {
    // Match the archive’s topical threshold. Relevance is not a truth score.
    const score = hit.scores?.rerank
    const text = hit.text?.trim()
    if (!text || !hit.source_title || typeof score !== 'number' || score < .30 || seen.has(text)) continue
    const flags = new Set(hit.epistemic)
    if (flags.has('asset_note') || flags.has('scene_text')) continue
    seen.add(text)
    results.push({
      title: hit.source_title,
      publisher: hit.publisher ?? '',
      url: hit.url && /^https?:\/\//i.test(hit.url) ? hit.url : undefined,
      text,
      lang: hit.lang ?? '',
      kind: flags.has('caption') ? 'Photo caption'
        : flags.has('curated_note') ? 'Archive note'
        : flags.has('translation') ? 'Translation' : 'Passage',
    })
    if (results.length === 3) break
  }
  return results
}

// A handful of documented landmarks from backend/app/story/camerino_pois.json.
// Keep location matching local. Only the name goes to the archive search.
const landmarks: [string, number, number][] = [
  ['Teatro Filippo Marchetti', 43.135428, 13.067384],
  ['Statua di Sisto V', 43.135774, 13.068178],
  ['Palazzo Ducale', 43.135567, 13.068503],
  ['Basilica di San Venanzio', 43.137620, 13.073963],
  ['Rocca Borgesca', 43.130814, 13.063428],
  ['Chiesa di Santa Chiara', 43.139298, 13.072773],
]

export function nearbyLandmark(lat?: number, lon?: number) {
  if (lat == null || lon == null) return
  const metres = 111195
  let best = 700
  let place: string | undefined
  for (const [name, y, x] of landmarks) {
    const distance = metres * Math.hypot(y - lat, (x - lon) * Math.cos(y * Math.PI / 180))
    if (distance < best) {
      best = distance
      place = name
    }
  }
  return place
}
