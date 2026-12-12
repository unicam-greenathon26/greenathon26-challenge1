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

test('clouds drift independently of the sun and the evening pass loads near the finish', async ({ page }) => {
  const files = []
  page.on('request', request => {
    if (request.url().includes('/clouds-')) files.push(request.url().split('/').pop())
  })
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  expect(files).toEqual([])
  const metrics = await page.evaluate(async () => {
    const { Scene, Vector3, WebGLRenderer, PerspectiveCamera, Fog } = await import('./vendor/three.module.min.js')
    const { atmosphere } = await import('./js/atmosphere.js')
    const renderer = new WebGLRenderer()
    const w = 240, h = 132
    renderer.setSize(w,h)
    const gl = renderer.getContext()
    const scene = new Scene()
    scene.fog = new Fog(0xffffff,40,190)
    const camera = new PerspectiveCamera(35, w/h, .3, 600)
    const sun = new Vector3(-75,96,44).normalize()
    const weather = atmosphere(scene,sun)
    const sky = scene.children[0].material.uniforms
    async function waitFor(test) {
      for (let i=0; i<200; i++) {
        if (test()) return
        await new Promise(resolve => setTimeout(resolve,20))
      }
      throw Error('Cloud bank did not arrive')
    }
    function image() {
      renderer.render(scene,camera)
      const pixels = new Uint8Array(w*h*4)
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
      return pixels
    }
    const compare = (a,b) => a.reduce((s,n,i) => s+Math.abs(n-b[i]),0)
    await waitFor(() => !sky.clearSky.value)
    const single = sky.noonCloud.value === sky.amberCloud.value
    camera.lookAt(1,.4,.59)
    weather(0,.15,0)
    const day = image()
    weather(0,.15,0)
    const pause = compare(day,image())
    weather(24,.15,0)
    const breeze = compare(day,image())
    sun.set(-75,30,44).normalize()
    weather(0,1,1)
    await waitFor(() => sky.noonCloud.value !== sky.amberCloud.value)
    camera.lookAt(sun)
    const evening = image()
    const center = 4*((h/2)*w+w/2)
    const disc = [...evening.slice(center,center+3)]
    const error = gl.getError()
    renderer.dispose()
    return { pause, breeze, single, disc, error }
  })
  expect(files).toEqual(['clouds-day.webp', 'clouds-evening.webp'])
  expect(metrics.single).toBe(true)
  expect(metrics.pause).toBe(0)
  expect(metrics.breeze).toBeGreaterThan(50000)
  expect(Math.min(...metrics.disc)).toBeGreaterThan(220)
  expect(metrics.error).toBe(0)
})
