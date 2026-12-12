import { test, expect } from '@playwright/test'

test('the phone camera keeps the guide between the controls on turns and on a reverse trip', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Vector3 } = await import('./vendor/three.module.min.js')
    const { entrance, palaceDoor } = await import('./js/cavour.js')
    const { createTown } = await import('./js/town.js')
    const { ground } = await import('./js/grade.js')
    const canvas = { clientWidth: 390, clientHeight: 844 }
    let previous, direction, frames = 0, yaw = 0, distance = 0
    const feet = new Vector3(), dock = 142
    // Capture the real scene camera before rasterization, including the
    // off-axis projection used to leave room for the bottom controls.
    const renderer = {
      capabilities: { getMaxAnisotropy: () => 1 },
      shadowMap: {},
      render(scene, camera) {
        camera.updateMatrixWorld()
        const { x, z } = town.pointAt(town.s)
        feet.set(x, ground(x,z)+.057, z)
        const hat = feet.clone()
        hat.y += 1.95
        const base = (1 - feet.project(camera).y) * .5 * canvas.clientHeight
        const top = (1 - hat.project(camera).y) * .5 * canvas.clientHeight
        if (!(Math.abs(feet.x) < .02 && base + dock < canvas.clientHeight && top > 58 && top < base)) {
          throw Error('Lost sight of the guide at ' + town.s)
        }
        if (previous) {
          distance = Math.max(distance, previous.distanceTo(camera.position))
          yaw = Math.max(yaw, direction.angleTo(camera.quaternion))
        }
        previous = camera.position.clone()
        direction = camera.quaternion.clone()
        frames++
      },
    }
    const town = await createTown({ renderer, canvas,
      props: [
        { id: 'bonfire', at: 24, height: 3, side: 4.5 },
        { id: 'sword', at: -12, height: 4.8, side: 3.6, img: 'assets/street/sword_real.webp' },
      ],
    })
    await town.ready
    town.setDock(dock)
    function watch(n) {
      for (let i = 0; i < n; i++) town.update(1/30)
    }
    function start(s, focus) {
      town.place(s)
      town.lookAt(focus?.x, focus?.z)
      previous = null
      watch(1)
    }
    async function travel(s) {
      const arrival = town.walkTo(s)
      for (let i = 0; town.s !== s && i < 500; i++) watch(1)
      if (town.s !== s || !(await arrival)) throw Error('Missed stop ' + s)
    }

    start(592.5, entrance)
    await travel(586.25)
    town.lookAt(palaceDoor.x, palaceDoor.z)
    watch(90)
    await travel(592.5)
    town.lookAt(entrance.x, entrance.z)
    watch(90)
    for (const x of [-1,1,0]) {
      town.setInput(x,0)
      watch(48)
    }
    start(891)
    await travel(748)
    await travel(891)
    return { frames, distance, degrees: yaw*180/Math.PI }
  })
  expect(result.frames).toBeGreaterThan(800)
  expect(result.degrees).toBeLessThan(5)
  expect(result.distance).toBeLessThan(1.3)
})
