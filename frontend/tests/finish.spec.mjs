import { test, expect } from '@playwright/test'

test('the tabletop shader draws nine distinct swatches with and without a reflection map', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html')
  const rows = await page.evaluate(async () => {
    const THREE = await import('./vendor/three.module.min.js')
    const { softboxes } = await import('./js/softboxes.js')
    const { stageFinish } = await import('./js/finishes.js')
    const renderer = new THREE.WebGLRenderer({ alpha: true })
    const gl = renderer.getContext()
    const size = 96
    renderer.setSize(size,size)
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(30,1,.1,10)
    camera.position.set(0,0,4)
    const sun = new THREE.DirectionalLight(0xffefd7,2.1)
    sun.position.set(-5,7,5)
    sun.castShadow = true
    sun.shadow.radius = .21
    scene.add(sun,new THREE.HemisphereLight(0xe3edff,0xd39872,1.1))
    const geo = new THREE.SphereGeometry(.97,48,32)
    const count = geo.attributes.position.count
    const surface = new THREE.BufferAttribute(new Float32Array(count),1)
    const colors = new THREE.BufferAttribute(new Float32Array(count*3).fill(.32),3)
    geo.setAttribute('_finish',surface)
    geo.setAttribute('color',colors)
    const ball = new THREE.Mesh(geo)
    ball.castShadow = ball.receiveShadow = true
    scene.add(ball)
    const rgba = new Uint8Array(size*size*4)
    function sample(code) {
      surface.array.fill(code)
      surface.needsUpdate = true
      renderer.render(scene,camera)
      gl.readPixels(0,0,size,size,gl.RGBA,gl.UNSIGNED_BYTE,rgba)
      if (gl.getError() !== gl.NO_ERROR || !rgba[(size*size/2+size/2)*4]) throw Error('Empty swatch ' + code)
      return rgba.slice()
    }
    const rows = []
    for (const host of [renderer, { extensions: { has: () => false } }]) {
      const room = softboxes(host)
      scene.environment = room
      scene.environmentIntensity = .145
      stageFinish(room)(scene)
      const swatches = Array.from({ length: 9 }, (_, i) => sample(i))
      const distinct = swatches.every((s,i) =>
        swatches.slice(0,i).every(other => s.some((v,j) => Math.abs(v-other[j])>2)))
      const steady = sample(0).every((v,i) => swatches[0][i]===v)
      rows.push({ reflection: !!room, steady, distinct, draws: renderer.info.render.calls })
      room?.dispose()
    }
    renderer.dispose()
    return rows
  })
  for (const row of rows) expect(row).toMatchObject({ steady: true, distinct: true, draws: 1 })
  expect(rows[1].reflection).toBe(false)
})
