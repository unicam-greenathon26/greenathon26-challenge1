import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Vector3, Sphere } from '../public/game/vendor/three.module.min.js'
import { screening } from '../public/game/js/occlusion.js'

test('only hide fully screened detail beyond the shadow buffer', () => {
  const prepare = screening([{ a: [-4,0], dx: 8, dz: 0, nx: 0, nz: 1, len: 8, base: 0, h: 7 }])
  const hidden = prepare(new Vector3(0,3,7))
  const item = (x,y,z,r=1) => new Sphere(new Vector3(x,y,z),r)
  assert.ok(hidden(item(0,3,-14)))
  assert.ok(!hidden(item(0,3,-3)))
  assert.ok(!hidden(item(0,3,3)))
  assert.ok(!hidden(item(11,3,-14)))
  assert.ok(!hidden(item(0,13,-14)))
  assert.ok(!hidden(item(0,-5,-14)))
  assert.ok(!hidden(item(0,3,-14,9)))
  assert.ok(!prepare(new Vector3(8,3,7))(item(0,3,-14)))
  assert.ok(!prepare(new Vector3(0,3,-7))(item(0,3,-14)))
})
