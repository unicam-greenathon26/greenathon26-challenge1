import test from 'node:test'
import assert from 'node:assert/strict'
import { lensPath } from '../public/game/js/lens.js'

const same = (a,b) => assert.ok(Math.abs(a-b) < 1e-10, a+' != '+b)

test('close-ups reverse along the same path, including a stationary subject and full zoom', () => {
  for (const distance of [0,.001,1,6.45]) {
    for (const from of [1,3.5,16]) for (const to of [1,5,12.4,16]) {
      let last = 0
      for (let frame=0; frame<=120; frame++) {
        const t = frame/120
        const { zoom, fraction } = lensPath(from,to,distance,t)
        const back = lensPath(to,from,distance,1-t)
        same(1-fraction,back.fraction)
        same(zoom,back.zoom)
        assert.ok(fraction>=last && fraction<=1)
        assert.ok(zoom>=1 && zoom<=Math.max(from,to)+1e-10)
        if (!frame) { same(zoom,from); same(fraction,0) }
        if (frame===120) { same(zoom,to); same(fraction,1) }
        last = fraction
      }
    }
  }
})

test('the lens pulls back between subjects, with constant log scale at a fixed centre', () => {
  same(lensPath(1,16,0,.5).zoom,4)
  const traverse = lensPath(6,6,5,.5)
  assert.ok(traverse.zoom<2)
  same(traverse.fraction,.5)
})
