import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { Matrix4, PlaneGeometry, Vector3 } from '../public/game/vendor/three.module.min.js'
import { drape, paving } from '../public/game/js/drape.js'
import { along, cuts, ground, level, onGrade } from '../public/game/js/grade.js'
import { walkingLine } from '../public/game/js/route.js'

const data = JSON.parse(readFileSync(new URL('../public/game/assets/town/town.json', import.meta.url)))

test('the route climbs gradually, levels out for the cathedral and descends to a level finish', () => {
  const { points } = walkingLine(data)
  const heights = points.map(([x, z]) => ground(x, z))
  assert.equal(heights[0], 0)
  assert.ok(Math.max(...heights) > 40)
  assert.ok(heights.at(-1) < Math.max(...heights) - 10)
  for (let i = 1; i < heights.length; i++) {
    const [x, z] = points[i], [u, v] = points[i-1]
    assert.ok(Math.abs(heights[i] - heights[i-1]) <= Math.hypot(u-x, v-z) * .12 + 1e-8)
  }
  for (const cut of cuts) assert.ok(Math.abs(level(cut + .0001)-level(cut - .0001)) < .00003)
  for (const flat of [data.squares[0], points.slice(-15), ...data.buildings
    .filter(b => ['basilica','santamaria'].includes(b.mark)).map(b => b.p)]) {
    assert.equal(new Set(flat.map(([x,z]) => ground(x,z))).size, 1)
  }
})

test('crossing every contour preserves plan area, UVs and the offset above the cobbles', () => {
  const field = new PlaneGeometry(4000, 4000).rotateX(-Math.PI/2).translate(0,.057,0)
  const { position, uv } = drape(field).attributes
  let area = 0
  for (let i = 0; i < position.count; i += 3) {
    const points = [0,1,2].map(k => new Vector3().fromBufferAttribute(position, i+k))
    const [a,b,c] = points
    const centre = new Vector3().add(a).add(b).add(c).divideScalar(3)
    for (const p of points.concat(centre)) {
      assert.ok(Math.abs(p.y - ground(p.x,p.z) - .057) < .00004)
    }
    for (const [k,p] of points.entries()) {
      assert.ok(Math.abs(uv.getX(i+k) - (.5+p.x/4000)) < 1e-6)
      assert.ok(Math.abs(uv.getY(i+k) - (.5-p.z/4000)) < 1e-6)
    }
    area += ((b.z-a.z)*(c.x-a.x) - (b.x-a.x)*(c.z-a.z))/2
  }
  assert.ok(Math.abs(area/16000000 - 1) < .00001)
})

test('a rotated footprint follows the rise and leaves upright edges vertical', () => {
  for (const d of [85, 286, 501, 767, 881, ...cuts]) {
    const matrix = new Matrix4().makeRotationY(.42).setPosition(-.8*d, 0, .6*d)
    onGrade(matrix, .04)
    for (const x of [-1, 0, 1]) for (const z of [-1, 0, 1]) {
      const p = new Vector3(x,0,z).applyMatrix4(matrix)
      const q = new Vector3(x,3,z).applyMatrix4(matrix)
      // A single rigid patch spanning two planes can only approximate
      // their intersection. Keep even the outer corners within 1 cm.
      const error = Math.abs(level(along(p.x,p.z))+.04-p.y)
      assert.ok(error < .01)
      if ([85,286,501,881].includes(d)) assert.ok(error < 1e-8)
      assert.ok(q.sub(p).distanceTo(new Vector3(0,3,0)) < 1e-8)
    }
  }
})

test('street furniture finds the highest actual paving, including corners across grade cuts', () => {
  const surface = paving()
  const slab = (x,z,w,h,turn=0) => drape(new PlaneGeometry(w,h)
    .rotateX(-Math.PI/2).rotateY(turn).translate(x,0,z))
  surface.add(slab(-166,59,48,3), .02)
  surface.add(slab(-165,59,8,8,Math.PI/4), .035)
  surface.add(slab(-165,59,24,16), -.03)
  assert.equal(surface.at(-165,59), .035)
  assert.equal(surface.at(-165,63.9), .035)
  assert.equal(surface.at(-171,59), .02)
  assert.equal(surface.at(-181,59), .02)
  assert.equal(surface.at(-169,63.9), -.03)
  assert.equal(surface.at(-166,67.1), -.1)
})
