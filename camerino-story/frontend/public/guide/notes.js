import { places } from './places.js'
import { SECTIONS, TOOL } from '../game/js/content.js'

// Only the selected, sourced facts already written for the festival chapters
// are included. A search returns matching notes and never generates an answer.
function fact(section, index, aliases) {
  const { facts, label } = SECTIONS.find(s => s.id === section)
  const { text, source } = facts[index]
  return { aliases, title: label, text, publisher: source.label, url: source.url }
}
function example(index, aliases) {
  const { q, a, source } = TOOL.examples[index]
  return { aliases: [...aliases, q.en, q.it], title: source.label, text: a, url: source.url }
}

const catalogue = [
  ...places,
  fact('camerino', 0, ['festival', '1982', '18 may', '18 maggio', 'corsa alla spada', 'palio', 'festa', 'founded', 'founded in', 'nata']),
  fact('camerino', 1, ['terziere', 'terzieri', 'sossanta', 'di mezzo', 'muralto', 'districts', 'banners', 'flags', 'stendardi', 'colours', 'colors', 'colori']),
  fact('camerino', 2, ['earthquake', 'terremoto', 'sisma', '2016', '2023']),
  fact('camerino', 3, ['races', 'palietto', 'staffetta', 'giovani in corsa', 'gare']),
  fact('vigilia', 0, ['17 may', '17 maggio', 'candles', 'ceri', 'offerta', 'vigilia', 'drums', 'tamburi']),
  fact('vigilia', 1, ['bonfire', 'focaraccio', 'falo', 'vigilia']),
  fact('corteo', 0, ['procession', 'corteo', 'participants', 'figuranti', 'costumes', 'costumi']),
  fact('corteo', 1, ['procession', 'corteo', 'giovanna malatesta', 'lord and lady', 'giulio cesare']),
  fact('corteo', 2, ['da varano', 'duke', 'duca', 'giovanni maria']),
  fact('corsa', 0, ['corsa alla spada', 'race', 'corsa', 'athletes', 'atleti', 'runners', 'corridori', 'percorso']),
  fact('corsa', 1, ['percorso', 'route', 'streets', 'strade', 'regolamento']),
  fact('corsa', 2, ['relay', 'staffetta', 'palio di santa camilla']),
  fact('corsa', 3, ['libro rosso', '1345', '1515', '1527', 'history', 'storia', 'medieval', 'medioevo']),
  example(0, ['2026', 'winner', 'winners', 'won', 'vincitore', 'vinto', 'zagaglia']),
  example(1, ['standing', 'seated', 'seduto', 'in piedi']),
  example(2, ['2020']),
]

const normalize = text => text.toLowerCase().normalize('NFD')
  .replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, ' ').trim()

export function lookup(query, language = 'en') {
  const lang = language === 'it' ? 'it' : 'en'
  const words = ' ' + normalize(query) + ' '
  const matches = []
  for (const note of catalogue) {
    const score = Math.max(...note.aliases.map(alias => {
      const term = normalize(alias)
      return words.includes(' ' + term + ' ') ? term.length : 0
    }))
    if (score) matches.push({ note, score })
  }
  if (!matches.length && words.includes(' camerino ')) {
    for (const name of ['Piazza Cavour', 'Palazzo Ducale', 'Rocca Borgesca']) {
      matches.push({ note: places.find(p => p.title === name), score: 1 })
    }
  }
  return matches.sort((a, b) => b.score - a.score).slice(0, 3).map(({ note }) => ({
    title: note.title[lang] ?? note.title, publisher: note.publisher ?? '',
    text: note.text[lang], url: note.url, lang, kind: 'Saved note',
    flags: [lang === 'it' ? 'Scheda salvata' : 'Saved note'],
  }))
}
