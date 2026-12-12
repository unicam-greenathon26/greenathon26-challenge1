import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { SECTIONS } from '../public/game/js/content.js'
import { clues } from '../public/game/js/clues.js'

for (const { id } of SECTIONS) {
  test(id + ' has three bilingual choices attached to real model geometry', () => {
    const { choices, question, answer, story } = clues[id]
    assert.equal(choices.length, 3)
    assert.equal(choices.filter(choice => choice === answer).length, 1)
    for (const language of ['en', 'it']) {
      assert.ok([question, story, ...choices].every(text => text[language]?.trim()))
      assert.equal(new Set(choices.map(choice => choice[language])).size, 3)
    }

    // Renaming a group in Blender must not silently break a playable round.
    const data = readFileSync(new URL('../public/game/assets/stage/' + id + '.glb', import.meta.url))
    const { nodes } = JSON.parse(data.toString('utf8', 20, 20 + data.readUInt32LE(12)))
    const hasShape = node => node.mesh != null || node.children?.some(i => hasShape(nodes[i]))
    for (const name of choices.flatMap(choice => choice.parts)) {
      const group = nodes.find(node => node.name === name)
      assert.ok(group && hasShape(group), name)
    }
  })
}
