import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { walkingLine } from '../public/game/js/route.js'
import { palaceWalls, portico } from '../public/game/js/cavour.js'
import { streetClearance } from '../public/game/js/clearance.js'
import { tracking } from '../public/game/js/tracking.js'

test('a corner can enter the camera corridor without touching its centreline', () => {
  const { reach, indoors } = streetClearance([
    { p: [[.23, -4], [2, -2], [2, -5]] },
    { p: [[-5, 0], [-4, 1], [-4, -1]] },
  ])
  assert.equal(indoors(0,-4), false)
  assert.equal(indoors(1,-4), true)
  assert.equal(indoors(-4.5,0), true)
  assert.equal(reach(0,0,0,10,.2), 10)
  const clipped = reach(0,0,0,10,.4)
  assert.ok(clipped > 3.4 && clipped < 3.5)
  assert.ok(Math.abs(reach(0,0,Math.PI/2,10,.4) - 3.6) < 1e-6)
  assert.equal(reach(0,0,Math.PI,10,.4), 10)
})

const data = JSON.parse(readFileSync(new URL('../public/game/assets/town/town.json', import.meta.url)))
const { points, step } = walkingLine(data)
const { reach, indoors } = streetClearance([...data.buildings, { p: portico }, { p: palaceWalls }])
const view = tracking(points, step, reach)

test('the full course keeps room behind the guide, including between surveyed stations', () => {
  let prev = view(0)
  for (let i = 1; i < points.length; i++) {
    const [x,z] = points[i-1], [u,v] = points[i]
    for (let j = 1; j <= 8; j++) {
      const t = j/8, s = (i-1+t)*step
      const a = x + (u-x)*t, b = z + (v-z)*t
      const pose = view(s)
      const { back, yaw, speed } = pose
      assert.ok(back > 4.5 && back <= 9.61)
      assert.ok(back <= reach(a,b,yaw,10) + 1e-6, 'narrow corridor at ' + s)
      assert.ok(!indoors(a - back*Math.sin(yaw), b - back*Math.cos(yaw)))
      assert.ok(speed >= 8 && speed <= 20)
      assert.ok(Math.abs(yaw-prev.yaw)*8*speed/step < 1.51, 'turns too fast at ' + s)
      assert.ok(Math.abs(back-prev.back)*8/step < .38, 'camera jump at ' + s)
      prev = pose
    }
  }
})

test('looking around in narrow lanes brings the view closer without swinging into buildings', () => {
  for (let i = 1; i < points.length; i++) {
    const [x,z] = points[i-1], [u,v] = points[i]
    for (const t of [.25,.5,.75,1]) {
      const s = (i-1+t)*step
      for (const pan of [-1,-.8,-.4,-.2,.2,.4,.8,1]) {
        const { back, yaw } = view(s,pan)
        const space = reach(x + (u-x)*t, z + (v-z)*t, yaw, 10)
        assert.ok(back >= 4.19 && back <= space + 1e-6, 'pan at ' + s)
      }
    }
  }
})
