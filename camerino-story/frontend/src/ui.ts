import type { Card, Nearby, Section } from './types'

export const KIND: Record<Card['kind'], { label: string; icon: string }> = {
  storia: { label: 'Story', icon: 'book' },
  da_vedere: { label: 'What to see', icon: 'eye' },
  da_fare: { label: 'What to do', icon: 'walk' },
  curiosita: { label: 'Did you know', icon: 'bulb' },
  info: { label: 'Good to know', icon: 'info' },
}

// Ordine di lettura delle card: posizioni del contratto -> sequenza verticale
const ORDER = { left: 0, right_top: 1, right_bottom: 2 } as const
export const orderedCards = (s: Section) => [...s.cards].sort((a, b) => ORDER[a.position] - ORDER[b.position])

// Immagini di sfondo di una sezione (backend vecchio: solo `image`)
export const sectionImages = (s: Section) => (s.images?.length ? s.images : s.image ? [s.image] : [])

// Il backend vecchio non manda `answered`: senza fonti né immagini la sezione è un "non lo so"
export const isAnswered = (s: Section) => s.answered ?? s.sources.length > 0

export function domain(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, '')
  } catch {
    return ''
  }
}

// Le fonti arrivano per chunk: più chunk della stessa pagina diventano una sola citazione numerata.
export type Cite = { n: number; title: string; url: string; domain: string; ids: number[] }

export function citations(s: Section): Cite[] {
  const byUrl = new Map<string, Cite>()
  for (const src of s.sources) {
    const hit = byUrl.get(src.url)
    if (hit) hit.ids.push(src.id)
    else byUrl.set(src.url, { n: byUrl.size + 1, title: cleanTitle(src.title, src.url), url: src.url, domain: domain(src.url), ids: [src.id] })
  }
  return [...byUrl.values()]
}

export function citesFor(card: Card, cites: Cite[]) {
  const ns = new Set<number>()
  for (const id of card.source_ids) {
    const c = cites.find((x) => x.ids.includes(id))
    if (c) ns.add(c.n)
  }
  return [...ns].sort((a, b) => a - b)
}

// "Rocca Borgesca – Comune di Camerino" -> "Rocca Borgesca"
function cleanTitle(title: string, url: string) {
  const t = (title || '').split(/\s[–|-]\s/)[0].trim()
  return t || domain(url)
}

// "Rocca Borgesca, Località Caselle, Camerino, Macerata, Marche, Italia" -> "Località Caselle, Camerino"
export function addressLine(name: string, display: string) {
  const parts = display.split(',').map((p) => p.trim()).filter((p) => p && p !== name)
  const cut = parts.findIndex((p) => /^camerino$/i.test(p))
  const kept = cut >= 0 ? parts.slice(0, cut + 1) : parts.slice(0, 2)
  return kept.slice(-2).join(', ') || 'Camerino'
}

const NEAR: Record<string, [string, string]> = {
  castle: ['castle', 'Castle'],
  fort: ['castle', 'Fortress'],
  city_walls: ['castle', 'City walls'],
  monument: ['star', 'Monument'],
  memorial: ['star', 'Memorial'],
  attraction: ['star', 'Attraction'],
  artwork: ['star', 'Artwork'],
  viewpoint: ['eye', 'Viewpoint'],
  museum: ['museum', 'Museum'],
  gallery: ['museum', 'Gallery'],
  place_of_worship: ['church', 'Church'],
  church: ['church', 'Church'],
  restaurant: ['food', 'Restaurant'],
  fast_food: ['food', 'Food'],
  pizzeria: ['food', 'Pizzeria'],
  cafe: ['cup', 'Café'],
  bar: ['cup', 'Bar'],
  pub: ['cup', 'Pub'],
  ice_cream: ['cup', 'Gelato'],
  park: ['tree', 'Park'],
  garden: ['tree', 'Garden'],
  playground: ['tree', 'Playground'],
  hotel: ['bed', 'Hotel'],
  guest_house: ['bed', 'Guest house'],
  hostel: ['bed', 'Hostel'],
  fountain: ['pin', 'Fountain'],
  theatre: ['museum', 'Theatre'],
  library: ['book', 'Library'],
  city_gate: ['castle', 'City gate'],
  palace: ['castle', 'Palace'],
  archaeological_site: ['star', 'Archaeological site'],
  ruins: ['star', 'Ruins'],
  wayside_shrine: ['church', 'Shrine'],
}

export function nearbyMeta(n: Nearby) {
  const hit = NEAR[n.category]
  if (hit) return { icon: hit[0], label: hit[1] }
  const label = n.category === 'poi' ? 'Place' : n.category.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())
  return { icon: 'pin', label }
}

export const meters = (m: number) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1)} km`)
