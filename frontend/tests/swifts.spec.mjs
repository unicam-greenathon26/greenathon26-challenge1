import { test, expect } from '@playwright/test'

test('the two sky flocks share one Cycles sheet, advance all 192 frames and stop at night', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  const requests = []
  page.on('request', request => { if (request.url().endsWith('/panorama/swift.webp')) requests.push(request) })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  const wing = page.locator('.swift').first()
  const states = () => wing.evaluate(node => node.getAnimations().map(anim => anim.playState))
  await expect(wing).toBeHidden()
  expect(requests).toHaveLength(0)
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(wing).toBeVisible()
  await expect.poll(() => requests.length).toBe(1)
  await page.getByRole('button', { name: 'Pause landscape animation' }).click()
  await expect.poll(states).toEqual(['paused', 'paused', 'paused'])
  const film = await wing.evaluate(node => {
    const animations = node.getAnimations()
    const style = getComputedStyle(node)
    const cells = []
    // Seek within the second loop so even the longest phase offset stays positive.
    for (let frame = 0; frame <= 192; frame++) {
      for (const a of animations) a.currentTime = 8000 + a.effect.getTiming().delay + (frame + .5) * 1000 / 24
      const x = parseFloat(style.backgroundPositionX) * 15 / 100
      const y = parseFloat(style.backgroundPositionY) * 11 / 100
      cells.push(Math.round(x) + 16 * Math.round(y))
    }
    return cells
  })
  expect(film).toEqual(Array.from({ length: 193 }, (_, i) => i % 192))
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect.poll(states).toEqual(['running', 'running', 'running'])
  await page.getByRole('button', { name: 'Night', exact: true }).click()
  await expect.poll(states).toEqual(['paused', 'paused', 'paused'])
  expect(requests).toHaveLength(1)
})

test('the birds clear the three towers, turn with their paths and pause in flight', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene, Vector3 } = await import('./vendor/three.module.min.js')
    const { circling } = await import('./js/swifts.js')
    const { ground } = await import('./js/grade.js')
    const spots = {
      basilica: { x: 19.53, z: 11.17 },
      duomo: { x: -398.91, z: 216.08 },
      santamaria: { x: -765.58, z: 647.24 },
    }
    const scene = new Scene()
    const fly = await circling(scene, spots)
    const birds = scene.children
    const front = new Vector3(0, 0, 1)
    const wing = birds[0].getObjectByName('Hand_wing')
    const camera = { position: new Vector3() }
    // A conservative 29 m height covers the cathedral's two towers.
    for (const { x, z } of Object.values(spots)) {
      camera.position.set(x, ground(x, z) + 3, z)
      fly(0, camera)
      const pose = wing.quaternion.clone()
      const start = birds[0].position.clone()
      fly(0, camera)
      if (!pose.equals(wing.quaternion) || !start.equals(birds[0].position)) throw Error('Flight advanced on pause')
      let flex = 0
      for (let frame = 0; frame < 36 * 12; frame++) {
        const previous = birds.map(bird => bird.position.clone())
        fly(1 / 12, camera)
        flex = Math.max(flex, pose.angleTo(wing.quaternion))
        for (const [i, bird] of birds.entries()) {
          const altitude = bird.position.y - ground(bird.position.x, bird.position.z)
          const path = bird.position.clone().sub(previous[i]).normalize()
          const nose = front.clone().applyQuaternion(bird.quaternion)
          if (!bird.visible || altitude < 24 || bird.position.y - ground(x, z) < 31) throw Error('Low flight')
          if (path.dot(nose) < .999) throw Error('Sideways flight')
          if (birds.slice(i + 1).some(other => bird.position.distanceTo(other.position) < 2.5)) throw Error('Crossing wings')
        }
      }
      if (flex < .15) throw Error('Rigid wrist')
    }
    camera.position.set(-180, 0, 0)
    fly(1, camera)
    return { count: birds.length, hidden: birds.every(b => !b.visible) }
  })
  expect(result).toEqual({ count: 5, hidden: true })
})
