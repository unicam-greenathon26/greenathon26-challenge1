import { test, expect } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html')
})

test('all six boots move with the slats while planted, including between Blender frames', async ({ page }) => {
  const race = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { Vector3 } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/corsa.glb'))
    const feet = [], road = [], planted = [], last = []
    root.traverse(node => {
      if (node.name.startsWith('Boot')) feet.push(node)
      if (node.name.startsWith('Travelling')) road.push(node)
    })
    const samples = 8, rate = 24*samples, speed = 5.84*4/6
    const point = new Vector3()
    let lowest = Infinity, highest = 0, slip = 0, speedError = 0, steps = 0
    for (let frame=0; frame<144*samples; frame++) {
      const t = frame/rate
      mixer.setTime(t)
      root.updateMatrixWorld(true)
      road.forEach((stone, i) => {
        const { y,z } = stone.position
        // Inside the straight run the road goes towards the back of the stage.
        if (y>.15 && z>-.24 && z<1.6 && last[i]) {
          speedError = Math.max(speedError, Math.abs((last[i]-z)*rate-speed))
        }
        last[i] = z
      })
      feet.forEach((boot, i) => {
        const lane = Math.floor(i/2)-1
        const age = (frame/samples+5*lane+i%2*8+16)%16
        const vertices = boot.geometry.attributes.position
        let z = Infinity
        for (let k=0; k<vertices.count; k++) {
          point.fromBufferAttribute(vertices,k).applyMatrix4(boot.matrixWorld)
          z = Math.min(z, point.y-.227)
        }
        lowest = Math.min(lowest,z)
        if (age>5) return
        if (!age) steps++
        highest = Math.max(highest,z)
        // Follow the toe pivot relative to the moving surface during heel lift.
        point.set(0,-.162,.303).applyMatrix4(boot.matrixWorld)
        point.z += speed*t
        if (!age || !planted[i]) planted[i] = point.clone()
        slip = Math.max(slip, Math.hypot(point.x-planted[i].x, point.z-planted[i].z))
      })
    }
    return { boots: feet.length, rows: road.length, steps, lowest, highest, slip, speedError }
  })
  expect(race).toMatchObject({ boots: 6, rows: 27, steps: 54 })
  expect(race.lowest).toBeGreaterThan(-.0001)
  expect(race.highest).toBeLessThan(.002)
  expect(race.slip).toBeLessThan(.0005)
  expect(race.speedError).toBeLessThan(.001)
})

test('the flag clue stays tappable throughout the jump, wind and confetti', async ({ page }) => {
  const result = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { PerspectiveCamera } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const { makePicker } = await import('./js/picking.js')
    const { clues } = await import('./js/clues.js')
    const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/spada.glb'))
    const camera = new PerspectiveCamera(26, .78, .1, 80)
    camera.zoom = 1.02
    camera.updateProjectionMatrix()
    const canvas = document.createElement('canvas')
    canvas.style.cssText = 'position:fixed;inset:0;width:390px;height:500px'
    const marker = document.createElement('i')
    document.body.append(canvas)
    const picker = makePicker(canvas, camera)
    const { parts } = clues.spada.answer
    const hits = [], joints = []
    root.traverse(node => { if (node.isSkinnedMesh) joints.push(node.skeleton.bones.length) })
    picker.listen(root, parts, hit => hits.push(hit))
    const d = 8.86 / camera.aspect / (2 * Math.tan(camera.fov * Math.PI / 360))
    for (let frame=0; frame<144; frame+=3) {
      const yaw = [.04, .16, .29][frame/3%3]
      const tilt = .31 + .029 * Math.cos(frame/17)
      const focus = 1.6976
      camera.position.set(d*Math.sin(yaw)*Math.cos(tilt), focus+d*Math.sin(tilt), d*Math.cos(yaw)*Math.cos(tilt))
      camera.lookAt(0, focus, 0)
      camera.updateMatrixWorld(true)
      mixer.setTime(frame/24)
      root.updateMatrixWorld(true)
      picker.mark(parts[0], marker)
      const point = {
        isPrimary: true,
        clientX: parseFloat(marker.style.left)*3.9,
        clientY: parseFloat(marker.style.top)*5,
      }
      for (const type of ['pointerdown', 'pointerup', 'click']) canvas.dispatchEvent(new PointerEvent(type, point))
    }
    canvas.remove()
    return { joints, interactions: hits.length, correct: hits.filter(hit => hit === parts[0]).length }
  })
  expect(result).toEqual({ joints: [14, 14, 14], interactions: 48, correct: 48 })
})
