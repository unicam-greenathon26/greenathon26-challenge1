import pins from './atlas-pins.json'

export type Layout = keyof typeof pins
type Site = keyof typeof pins.wide
type Label = readonly [number, number]

// The dots come from the physical cameras. Only the captions move away
// from their sites, to leave enough room for names and 44px touch targets.
export const sites = [
  {
    id: 'venanzio', name: 'San Venanzio',
    question: 'How did the Basilica of San Venanzio change over time?',
    wide: [88, 81], tall: [74, 8],
  },
  {
    id: 'domenico', name: 'San Domenico',
    question: 'What was the Convento di San Domenico used for?',
    wide: [80, 20], tall: [29, 21],
  },
  {
    id: 'cavour', name: 'Piazza Cavour',
    question: 'What can I see in Piazza Cavour?',
    wide: [59, 67], tall: [74, 37],
  },
  {
    id: 'francesco', name: 'San Francesco',
    question: 'How old is the church of San Francesco in Camerino?',
    wide: [40, 12], tall: [27, 59],
  },
  {
    id: 'santamaria', name: 'Santa Maria in Via',
    question: 'Who built Santa Maria in Via?',
    wide: [17, 26], tall: [65, 72],
  },
  {
    id: 'rocca', name: 'Rocca Borgesca',
    question: 'Who built the Rocca Borgesca?',
    wide: [13, 80], tall: [37, 92],
  },
] as const satisfies readonly {
  id: Site, name: string, question: string, wide: Label, tall: Label
}[]

export function plan(layout: Layout) {
  return sites.map(site => {
    const [x, y] = site[layout]
    const [dotX, dotY] = pins[layout][site.id]
    return { ...site, x, y, dotX: dotX!, dotY: dotY! }
  })
}

export function linkedSite() {
  return sites.findIndex(site => location.hash === '#map/' + site.id)
}
