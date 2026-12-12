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

test('guests keep their feet planted and the podium jump follows gravity', async ({ page }) => {
  const values = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { Vector3 } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const loader = new GLTFLoader()
    const counts = [], point = new Vector3()
    let lowest = Infinity, highest = 0, slip = 0, airborne = 0, error = 0
    for (const id of ['camerino','vigilia','corteo','spada']) {
      const { root, mixer } = playSet(await loader.loadAsync('assets/stage/' + id + '.glb'))
      const boots = [], marks = []
      const prize = id === 'spada'
      const surface = prize ? .667 : .083
      root.traverse(node => { if (node.name.startsWith('Boot')) boots.push(node) })
      counts.push(boots.length)
      for (let frame=0; frame<144; frame+=prize ? .125 : 1) {
        mixer.setTime(frame/24)
        root.updateMatrixWorld(true)
        const age = ((frame+24)%48-24)/24
        const rise = prize ? Math.max(0, 4.905*(.25**2-age**2)) : 0
        if (prize) {
          const body = root.getObjectByName('Festival_guest')
          error = Math.max(error,Math.abs(body.position.y - surface - rise))
        }
        boots.forEach((boot,i) => {
          const vs = boot.geometry.attributes.position
          let clearance = Infinity
          for (let j=0; j<vs.count; j++) {
            point.fromBufferAttribute(vs,j).applyMatrix4(boot.matrixWorld)
            clearance = Math.min(clearance,point.y - surface)
          }
          lowest = Math.min(lowest, clearance)
          if (rise > 0) {
            if (clearance > .002) airborne++
            return
          }
          highest = Math.max(highest, clearance)
          boot.getWorldPosition(point)
          marks[i] ??= point.clone()
          slip = Math.max(slip, point.distanceTo(marks[i]))
        })
      }
    }
    return { counts, lowest, highest, slip, airborne, error }
  })
  expect(values.counts).toEqual([2,4,8,2])
  expect(values.lowest).toBeGreaterThan(0)
  expect(values.highest).toBeLessThan(.0015)
  expect(values.slip).toBeLessThan(.0006)
  expect(values.airborne).toBe(3 * 2 * 95)
  expect(values.error).toBeLessThan(.00015)
})

test('alternating sticks touch the drumheads only on their beats', async ({ page }) => {
  const values = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { Matrix4, Vector3 } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const point = new Vector3(), relative = new Matrix4()
    const result = []
    for (const id of ['vigilia','corteo']) {
      const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/' + id + '.glb'))
      const sticks = [], beats = []
      root.traverse(node => { if (node.name.startsWith('Drumstick')) sticks.push(node) })
      let lowest = Infinity
      for (let frame=0; frame<144; frame+=.5) {
        mixer.setTime(frame/24)
        root.updateMatrixWorld(true)
        sticks.forEach((stick,i) => {
          const drum = stick.parent.parent.parent
          if (!drum.name.startsWith('Doublet')) throw Error('Missing drum for ' + stick.name)
          relative.copy(drum.matrixWorld).invert().multiply(stick.matrixWorld)
          const vs = stick.geometry.attributes.position
          let clearance = Infinity
          for (let j=0; j<vs.count; j++) {
            point.fromBufferAttribute(vs,j).applyMatrix4(relative)
            if (Math.hypot(point.x,point.z-.562) < .383) clearance = Math.min(clearance,point.y-.223)
          }
          if (clearance < .001) beats.push([frame,i])
          lowest = Math.min(lowest,clearance)
        })
      }
      result.push({ beats, lowest, sticks: sticks.length })
    }
    return result
  })
  for (const { sticks, lowest } of values) {
    expect(sticks).toBe(4)
    expect(lowest).toBeGreaterThan(0)
  }
  expect(values[0].beats).toEqual(Array.from({ length: 12 }, (_,i) => [[12*i,i%2],[12*i,3-i%2]]).flat())
  expect(values[1].beats).toEqual(Array.from({ length: 24 }, (_,i) => [6*i,[0,3,1,2][i%4]]))
})

test('Pip blinks on landing, winks once, and both feet meet the cover', async ({ page }) => {
  const values = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { Vector3 } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/archivio.glb'))
    root.updateMatrixWorld(true)
    const pip = root.getObjectByName('Pip')
    const eyes = pip.getObjectByName('Owl_gaze').children.filter(o => o.name.startsWith('Owl_blink'))
    // Read the height from the highest stacked, closed book.
    let top = -Infinity
    const point = new Vector3()
    root.traverse(node => {
      if (!node.name.startsWith('Bound_volume')) return
      const vs = node.geometry.attributes.position
      for (let j=0; j<vs.count; j++) {
        point.fromBufferAttribute(vs,j).applyMatrix4(node.matrixWorld)
        top = Math.max(top, point.y)
      }
    })
    let lowest = Infinity, highest = 0, flight = 0
    const expression = []
    const vs = pip.geometry.attributes.position
    for (let frame=0; frame<144; frame+=.25) {
      mixer.setTime(frame/24)
      root.updateMatrixWorld(true)
      if ([0,25,62,108,125,139].includes(frame)) {
        expression.push(eyes.map(eye => Math.round(100*eye.scale.y)))
      }
      const feet = [Infinity,Infinity]
      for (let j=0; j<vs.count; j++) {
        point.fromBufferAttribute(vs,j)
        if (point.y > .048 || Math.abs(point.x) < .055 || point.z < .06) continue
        const side = +(point.x > 0)
        feet[side] = Math.min(feet[side], point.applyMatrix4(pip.matrixWorld).y - top)
      }
      lowest = Math.min(lowest, ...feet)
      if (frame<=60 || frame>=111) highest = Math.max(highest, ...feet)
      else flight = Math.max(flight, Math.min(...feet))
    }
    return { lowest, highest, flight, expression }
  })
  expect(values.expression).toEqual([[100,100],[6,6],[6,6],[6,6],[100,6],[100,100]])
  expect(values.lowest).toBeGreaterThan(-.0001)
  expect(values.highest).toBeLessThan(.001)
  expect(values.flight).toBeGreaterThan(.45)
})

test('the 3D fire moves, holds when paused and loops seamlessly on both quality settings', async ({ page }) => {
  const values = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { PerspectiveCamera, Scene, WebGLRenderer } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const { bonfire } = await import('./js/bonfire.js')
    const camera = new PerspectiveCamera(38, 1, .1, 25)
    camera.position.set(1,2.1,5.3)
    camera.lookAt(0,1.56,0)
    const renderer = new WebGLRenderer()
    const size = 128
    renderer.setSize(size,size)
    const gl = renderer.getContext()
    const scene = new Scene()
    const loader = new GLTFLoader()
    const samples = []
    for (const small of [true,false]) {
      const { root, mixer } = playSet(await loader.loadAsync('assets/stage/vigilia.glb'))
      bonfire(root,mixer,small)
      const volume = root.getObjectByName('Updraft')
      // Isolate the animated shader from the lit logs and flying sparks.
      scene.add(volume)
      function sample(t) {
        mixer.setTime(t)
        renderer.render(scene,camera)
        const pixels = new Uint8Array(size*size*4)
        gl.readPixels(0,0,size,size,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
        return pixels.filter((_,k) => !(k%4))
      }
      const start = sample(0)
      function delta(data) {
        return start.filter((x,i) => Math.abs(x-data[i]) > 5).length
      }
      samples.push({
        sections: volume.geometry.instanceCount,
        calls: renderer.info.render.calls,
        lit: start.filter(x => x>120).length,
        held: delta(sample(0)), moved: delta(sample(.51)), seam: delta(sample(6)),
      })
      scene.remove(volume)
      volume.geometry.dispose()
      volume.material.uniforms.eddies.value.dispose()
      volume.material.dispose()
    }
    renderer.dispose()
    return samples
  })
  expect(values.map(v => v.sections)).toEqual([28,44])
  for (const sample of values) {
    expect(sample).toMatchObject({ calls: 1, held: 0, seam: 0 })
    expect(sample.lit).toBeGreaterThan(600)
    expect(sample.moved).toBeGreaterThan(380)
  }
})

test('all nine fountain spouts send a ripple outward when the falling water reaches the pool', async ({ page }) => {
  const values = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { Vector3 } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/rocca.glb'))
    const pond = root.getObjectByName('Ripples')
    const drops = pond.parent.children.filter(o => o.name.startsWith('Cascade'))
    const point = new Vector3()
    const base = pond.geometry.attributes.position
    const patches = new Map()
    const height = new Map()
    let minWave = Infinity, miss = 0, accelerationError = 0
    // Include two frames before the loop boundary to measure acceleration.
    for (let frame = -2; frame < 192; frame++) {
      mixer.setTime((frame + 192) / 24)
      for (const drop of drops) {
        const { x, y, z } = drop.position
        const [u, v] = height.get(drop) ?? []
        height.set(drop, [v, y])
        if (frame < 0 || drop.scale.x < .05 || !(v > .19605 && y < .19605)) continue
        // Map the tabletop back to the full-sized set in the film.
        const acceleration = (y - 2*v + u) * 24**2 * 3.27
        accelerationError = Math.max(accelerationError, Math.abs(acceleration + 9.81))
        let best = Infinity, index = 0
        for (let i = 0; i < base.count; i++) {
          const d = (base.getX(i) - x)**2 + (base.getZ(i) - z)**2
          if (d < best) { best = d; index = i }
        }
        miss = Math.max(miss, Math.sqrt(best))
        pond.getVertexPosition(index, point)
        minWave = Math.min(minWave, point.y - .196)
        patches.set(index, (patches.get(index) ?? 0) + 1)
      }
    }
    return { minWave, miss, accelerationError, regions: [...patches.values()] }
  })
  expect(values.regions).toEqual(Array(9).fill(24))
  expect(values.accelerationError).toBeLessThan(.005)
  expect(values.miss).toBeLessThan(.013)
  expect(values.minWave).toBeGreaterThan(.009)
})
