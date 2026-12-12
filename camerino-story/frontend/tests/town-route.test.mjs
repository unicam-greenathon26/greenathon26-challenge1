import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { walkingLine } from '../public/game/js/route.js'

const data = JSON.parse(readFileSync(new URL('../public/game/assets/town/town.json', import.meta.url)))
const { points, distances } = walkingLine(data)

test('walk follows the survey in order without losing either end of the course', () => {
  for (const i of [0, -1]) {
    const [x, z] = points.at(i), [a, b] = data.route.at(i)
    assert.ok(Math.hypot(x - a, z - b) < 1e-6)
  }
  assert.equal(distances.length, points.length)
  assert.equal(distances[0], 0)
  assert.ok(Math.abs(distances.at(-1) - data.length) < .001)
  for (let i = 1; i < points.length; i++) {
    const [x, z] = points[i], [a, b] = points[i - 1]
    const step = Math.hypot(x - a, z - b)
    assert.ok(distances[i] > distances[i - 1])
    assert.ok(step > .1 && step < .71, 'unexpected jump at ' + distances[i])
  }
})

test('there is room for the character between the line and every mapped wall', () => {
  // Check the whole polyline, including between its vertices at street corners.
  const walls = data.buildings.flatMap(({ p }) => p.map(([x, z], j) => {
    const [u, v] = p[(j + 1) % p.length]
    const dx = u - x, dz = v - z
    return { x, z, dx, dz, length2: dx*dx + dz*dz }
  }))
  for (let i = 1; i < points.length; i++) {
    const [x, z] = points[i], [a, b] = points[i - 1]
    for (const { x: u, z: v, dx, dz, length2 } of walls) {
      if (Math.abs(u - x) > Math.abs(dx) + 2 || Math.abs(v - z) > Math.abs(dz) + 2) continue
      for (let f = 0; f <= 1; f += .25) {
        const px = x + f * (a - x) - u, pz = z + f * (b - z) - v
        const t = Math.max(0, Math.min(1, (px * dx + pz * dz) / (length2 || 1)))
        const gap = Math.hypot(px - t * dx, pz - t * dz)
        assert.ok(gap > 1.1, 'wall too close at ' + distances[i])
      }
    }
  }
})
