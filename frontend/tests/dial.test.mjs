import { test } from 'node:test'
import assert from 'node:assert/strict'
import { clockwork } from '../public/game/js/dial.js'

test('two hands show Camerino time on both sides of the daylight-saving changes', () => {
  const hands = { Ore: { rotation: {} }, Minuti: { rotation: {} } }
  const clock = clockwork({ getObjectByName: name => hands[name] })
  function read(instant, h, m, s) {
    clock(Date.parse(instant))
    const minutes = m + s / 60
    const laps = name => -hands[name].rotation.z / (2 * Math.PI)
    assert.ok(Math.abs(laps('Minuti') % 1 - minutes / 60) < 1e-10)
    assert.ok(Math.abs(laps('Ore') - (h % 12 + minutes / 60) / 12) < 1e-10)
  }
  read('2026-03-29T00:59:59Z', 1, 59, 59)
  read('2026-03-29T01:00:00Z', 3, 0, 0)
  read('2026-07-12T02:30:25Z', 4, 30, 25)
  read('2026-07-12T02:30:53Z', 4, 30, 53)
  read('2026-10-25T00:59:59Z', 2, 59, 59)
  read('2026-10-25T01:00:00Z', 2, 0, 0)
  read('2026-12-11T23:00:00Z', 0, 0, 0)
})
