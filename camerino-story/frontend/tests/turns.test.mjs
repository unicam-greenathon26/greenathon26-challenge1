import { test } from 'node:test'
import assert from 'node:assert/strict'
import { turns } from '../public/game/js/turns.js'

test('two outward turns and one rewind settle on their spreads with four rustles', () => {
  const events = []
  const book = turns(i => events.push(i), () => events.push('turn'))
  book.move(-1)
  for (const target of [1, 2, 0]) {
    const start = book.tick(0)
    book.select(target)
    let last = start
    for (let i=0; i<128; i++) {
      const current = book.tick(1/60)
      assert.ok(Math.abs(current-last) < .02)
      assert.ok((current-last)*(target-start) >= 0)
      last = current
    }
    assert.equal(last, target)
  }
  assert.deepEqual(events, [1,'turn',2,'turn',0,'turn','turn'])
})

test('drag follows one finger, tolerates a reversal and can cancel on the seam', () => {
  const events = []
  const book = turns(i => events.push(i), () => events.push('turn'))
  book.start(1, 420)
  book.start(2, 0)
  book.drag(2, 200, 400)
  book.release(2, 200, 100, 400)
  assert.equal(book.tick(.01), 0)
  for (const x of [365, 366, 320, 340, 302, 354, 324]) {
    book.drag(1, x, 400)
    assert.equal(book.tick(.01), (420-x)/400 * 2.24)
  }
  book.cancel(1)
  for (let i=0; i<60; i++) book.tick(1/60)
  assert.equal(book.tick(.01), 0)
  assert.deepEqual(events, ['turn'])
})

test('taps and swipes advance silently without intermediate poses when motion is paused', () => {
  const pages = []
  const book = turns(i => pages.push(i), () => assert.fail('Unexpected sound'))
  let current = 0
  for (const [from,to,target] of [[255, 254, 1],[310,118,2],[305,305,2],[97,99,1],[144,296,0]]) {
    book.start(4, from)
    book.drag(4, to, 270)
    assert.equal(book.tick(.01,true), current)
    book.release(4,to,60,270)
    assert.equal(book.tick(.01,true), target)
    current = target
  }
  assert.deepEqual(pages, [1,2,1,0])
})
