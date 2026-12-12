// The Pages build marks its copies of the game and festival documents.
// Other builds keep the live archive and existing saved-example fallback.
export const savedOnly = globalThis.document?.documentElement?.dataset.archive === 'saved'

export const savedLabels = {
  offline: { en: 'Searching saved notes', it: 'Ricerca nelle schede salvate' },
  placeholder: { en: 'Search the saved archive…', it: 'Cerca nelle schede salvate…' },
  searching: { en: 'Searching the collection…', it: 'Ricerca in corso…' },
  savedExample: { en: 'Saved archive example', it: 'Esempio salvato dall’archivio' },
  pitch: {
    en: 'Explore a place or a festival tradition. Each saved note links to its source.',
    it: 'Scopri un luogo o una tradizione della festa. Ogni scheda rimanda alla fonte.',
  },
}

export async function savedNotes(question, lang = document.documentElement.lang) {
  const { lookup } = await import('./notes.js')
  return lookup(question, lang)
}

export function notesHtml(notes, t, esc, source) {
  const label = notes.length
    ? { en: 'Matching saved notes', it: 'Schede trovate' }
    : { en: 'No matching notes. Try San Venanzio or the race.', it: 'Nessuna scheda trovata. Prova San Venanzio o la corsa.' }
  return `<p class="notice">${esc(t(label))}</p>` + notes.map(note =>
    `<p class="claim">${esc(note.text)}</p><ul class="srcs">${source(note)}</ul>`
  ).join('')
}
