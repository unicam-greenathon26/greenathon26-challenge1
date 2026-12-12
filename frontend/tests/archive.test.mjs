import { test } from 'node:test'
import assert from 'node:assert/strict'
import { search } from '../public/game/js/rag.js'

const passage = (text, lang, rerank, ...epistemic) => ({
  source_title: 'Programme', text, lang, scores: { rerank }, epistemic,
})

test('the walk uses language to break close matches without demoting the subject', async t => {
  const hits = [
    passage('Presentation', 'it', 1, 'scene_text'),
    passage('Picture', 'it', 1, 'asset_note'),
    passage('Cathedral', 'en', .98),
    passage('Cathedral', 'en', .98),
    passage('Square', 'en', .70),
    passage('Piazza', 'it', .66),
    passage('Venue list', 'it', .29),
  ]
  t.mock.method(globalThis, 'fetch', async () => Response.json({ hits }))
  const it = await search('Duomo', 'it')
  assert.deepEqual(it.hits.map(h => h.text), ['Cathedral', 'Piazza', 'Square'])
  const en = await search('Duomo', 'en')
  assert.deepEqual(en.hits.map(h => h.text), ['Cathedral', 'Square', 'Piazza'])
})

test('a search with no relevant passages returns an empty result', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({
    hits: [passage('Venue list', 'it', .29), { text: 'Untitled' }, null],
  }))
  assert.deepEqual(await search('Duomo', 'it'), { ok: true, hits: [] })
})
