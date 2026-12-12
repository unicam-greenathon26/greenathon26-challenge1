import { test, expect } from '@playwright/test'
import { SECTIONS } from '../public/game/js/content.js'

test('all Blender sets decode with synchronized joints, finite poses and the right playback mode', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html')
  const longer = ['ducale', 'swift', 'navata', 'palazzo', 'duomo', 'santamaria', 'rocca']
  const tabletop = [...SECTIONS.map(s => s.id), 'medal', 'palazzo', 'duomo', 'santamaria', 'rocca']
  const actions = { guide: ['idle', 'walk', 'run', 'glide'], pip: ['idle', 'flight'] }
  const ids = [...SECTIONS.map(section => section.id), 'piazza', 'festa', 'medal', 'mercato', ...longer, ...Object.keys(actions)]
  const rows = await page.evaluate(async ({ names, tabletop }) => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { AnimationMixer, LoopOnce } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const loader = new GLTFLoader()
    const clips = []
    const finishes = new Set()
    for (const id of names) {
      const model = await loader.loadAsync('assets/stage/' + id + '.glb')
      if (!model.asset.generator.includes('Blender')) throw Error('Unexpected exporter for ' + id)
      const root = model.scene
      if (tabletop.includes(id)) root.traverse(node => {
        if (!node.isMesh || node.material.name === 'Light') return
        const mesh = node.geometry
        const codes = mesh.getAttribute('_finish')
        if (codes?.count !== mesh.attributes.position.count) throw Error('Missing finish on ' + node.name)
        // The shader uses flat interpolation. Every vertex of a face
        // must agree, irrespective of how a GPU orders the triangle.
        for (let i=0; i<mesh.index.count; i+=3) {
          const code = codes.getX(mesh.index.getX(i))
          if (codes.getX(mesh.index.getX(i+1)) !== code || codes.getX(mesh.index.getX(i+2)) !== code) {
            throw Error('Split finish on ' + node.name)
          }
          finishes.add(code)
        }
      })
      const pose = () => {
        root.updateMatrixWorld(true)
        const values = []
        root.traverse(node => { if (node.isMesh) values.push(...node.matrixWorld.elements) })
        if (!values.length || !values.every(Number.isFinite)) throw Error('Invalid pose for ' + id)
        return values
      }
      const mixer = model.animations.length > 1 ? new AnimationMixer(root) : playSet(model).mixer
      for (const clip of model.animations) {
        mixer.stopAllAction()
        const action = mixer.clipAction(clip).play()
        if (id === 'medal') {
          action.setLoop(LoopOnce, 1)
          action.clampWhenFinished = true
        }
        mixer.setTime(0)
        const first = pose()
        mixer.setTime(.371)
        const moving = pose().some((value, i) => Math.abs(value - first[i]) > .001)
        mixer.setTime(clip.duration)
        const returns = pose().every((value, i) => Math.abs(value - first[i]) < .0001)
        if (id === 'medal') {
          const last = pose()
          mixer.update(1)
          if (!pose().every((value, i) => value === last[i])) throw Error('Medal failed to settle')
        }
        const aligned = clip.tracks.every(track => track.times[0] === 0 &&
          Math.abs(track.times.at(-1) - clip.duration) < .001 && track.validate())
        clips.push({ id, name: clip.name, seconds: Math.round(clip.duration * 1000) / 1000, moving, returns, aligned })
      }
    }
    return { clips, finishes: [...finishes].sort() }
  }, { names: ids, tabletop })
  const expected = ids.flatMap(id => (actions[id] ?? [id]).map(name => ({
    id, name, seconds: id === 'medal' ? 3 : actions[id] ? 4 : longer.includes(id) ? 8 : 6,
    moving: true, returns: id !== 'medal', aligned: true,
  })))
  expect(rows.clips).toEqual(expected)
  expect(rows.finishes).toEqual([0,1,2,3,4,5,6,7,8,9])
})

test('street landmarks load on approach, preserve the stage shadows and respect pause', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene } = await import('./vendor/three.module.min.js')
    const { shadow } = await import('./js/contact.js')
    const { welcomeCrowds } = await import('./js/festa.js')
    const { cathedral, palace, sanctuary } = await import('./js/landmarks.js')
    const { entrance, palaceDoor } = await import('./js/cavour.js')
    const scene = new Scene()
    const sample = shadow(1, 1, .5)
    const plane = sample.geometry.attributes.position
    const before = plane.array.slice()
    const people = welcomeCrowds(scene, [{ x: 0, z: 0, design: 'Rosa', yaw: 0, scale: 1, radius: .5 }])
    const square = cathedral(scene)
    const court = palace(scene)
    const church = sanctuary(scene, { mx: 0, mz: 0, nx: 0, nz: 1 }, { x: 0, z: 0 })
    square(0, entrance)
    court(0, palaceDoor)
    church(0, { x: 0, z: 0 })
    await people
    const find = name => scene.getObjectByName(name)
    for (let i = 0; i < 100 && !(find('Campana') && find('Santuario') && find('CorteDucale')); i++) {
      await new Promise(resolve => setTimeout(resolve, 30))
    }
    const gate = find('CorteDucale')
    const folds = []
    gate.traverse(part => {
      if (/^(Festival rose|Pleat|Damask|Weighted tip)/.test(part.userData.name)) folds.push(part)
    })
    const still = () => {
      const pose = folds.map(part => part.quaternion.clone())
      return () => pose.filter((angle, i) => angle.equals(folds[i].quaternion)).length
    }
    const beforeBreeze = still()
    court(.67, palaceDoor)
    const moving = folds.length - beforeBreeze()
    const afterBreeze = still()
    court(0, palaceDoor)
    const held = afterBreeze()
    court(.1, { x: 0, z: 0 })
    const bell = find('Campana')
    const rest = bell.quaternion.clone()
    square(.62, entrance)
    const swung = !rest.equals(bell.quaternion)
    const pose = bell.quaternion.clone()
    square(0, entrance)
    const paused = pose.equals(bell.quaternion)
    square(.1, { x: 0, z: 0 })
    return {
      moving, held, leftCourt: !gate.parent.visible,
      stable: before.every((v, i) => plane.array[i] === v),
      swung, paused, hidden: !find('Duomo').visible, sanctuary: !!find('Santuario'),
      tabletop: !!find('Pip') || !!find('Piccione'),
    }
  })
  expect(result).toEqual({
    moving: 8, held: 8, leftCourt: true,
    stable: true, swung: true, paused: true, hidden: true, sanctuary: true, tabletop: false,
  })
})

test('crossing the line triggers one short celebration that can be paused and replayed', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const states = await page.evaluate(async () => {
    const { Scene } = await import('./vendor/three.module.min.js')
    const { celebration } = await import('./js/finish.js')
    const scene = new Scene()
    const tick = celebration(scene, { x: 0, z: 0, yaw: 0 })
    const paper = scene.getObjectByName('Coriandoli')
    const visible = (dt, remaining) => {
      tick(dt, remaining)
      return paper.visible
    }
    const initial = [visible(1, 10), visible(0, 0), visible(.85, 0)]
    const pose = paper.instanceMatrix.array.slice()
    tick(0, 0)
    const paused = pose.every((v, i) => paper.instanceMatrix.array[i] === v)
    return [...initial, paused, visible(7, 3), visible(1, 0), visible(1, 8), visible(.7, 0)]
  })
  expect(states).toEqual([false, false, true, true, false, false, false, true])
})

test('Pip leaves the rail, follows either gait and lands under reduced motion', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene, Vector3 } = await import('./vendor/three.module.min.js')
    const { createGuide, WALK, RUN } = await import('./js/guide.js')
    const guide = createGuide(new Scene())
    await guide.ready
    const { person, animate } = guide
    const rail = person.getObjectByName('Rail')
    const owl = person.getObjectByName('Pip')
    const wing = person.getObjectByName('Flight_feather')
    const sample = (speed, frames, reduced = false) => {
      for (let i = 0; i < frames; i++) {
        person.rotation.y += .02
        person.position.z += speed / 60
        animate(speed, 1 / 60, reduced)
      }
      return rail.getWorldPosition(new Vector3()).distanceTo(owl.getWorldPosition(new Vector3()))
    }
    const start = sample(0, 3)
    const high = sample(WALK, 64)
    const pose = wing.quaternion.clone()
    const flapping = sample(RUN, 7) > 1 && pose.angleTo(wing.quaternion) > .01
    const turn = sample(-RUN, 28)
    const land = sample(0, 63)
    sample(WALK, 25)
    const reduced = sample(RUN, 2, true)
    const paused = wing.quaternion.clone()
    const held = sample(WALK, 60, true)
    return { start, high, flapping, turn, land, reduced, held, still: paused.equals(wing.quaternion) }
  })
  for (const key of ['start', 'land', 'reduced', 'held']) expect(result[key]).toBeLessThan(.001)
  expect(result.high).toBeGreaterThan(1)
  expect(result.turn).toBeGreaterThan(1)
  expect(result.flapping && result.still).toBe(true)
})

test('the guide can still walk without the optional companion file', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.route('**/pip.glb', route => route.abort())
  await page.goto('/game/index.html')
  expect(await page.evaluate(async () => {
    const { Scene } = await import('./vendor/three.module.min.js')
    const { createGuide, WALK } = await import('./js/guide.js')
    const guide = createGuide(new Scene())
    await guide.ready
    const boot = guide.person.getObjectByName('Boot')
    const before = boot.quaternion.clone()
    guide.animate(WALK, .2, false)
    return guide.person.visible && !guide.person.getObjectByName('Pip') && !boot.quaternion.equals(before)
  })).toBe(true)
})

test('park planting follows the survey and leaves both street and camera space', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { gardenPlots } = await import('./js/gardens.js')
    const { walkingLine } = await import('./js/route.js')
    const town = await (await fetch('assets/town/town.json')).json()
    const { points } = walkingLine(town)
    const plots = gardenPlots(town, town.squares)
    const clear = plots.every(({ x, z }) => points.every(([u, v]) => (x-u)**2 + (z-v)**2 > 12**2))
    const path = [[0, 0], [100, 0]]
    const box = [[0, 30], [40, 30], [40, 70], [0, 70]]
    const garden = gardenPlots({
      route: path, roads: [{ p: [[80, -160], [80, 160]], w: 12 }], buildings: [{ p: box }],
    }, [box.map(([x, z]) => [x, -z])])
    const gaps = garden.every(({ x, z }) => Math.abs(x-80) > 6 &&
        (x < 0 || x > 40 || Math.abs(z) < 30 || Math.abs(z) > 70))
    return { clear, gaps, count: plots.length, types: new Set(plots.map(p => p.name)).size }
  })
  expect(result.count).toBeGreaterThan(300)
  expect(result.types).toBe(4)
  expect(result.clear).toBe(true)
  expect(result.gaps).toBe(true)
})

test('flower beds keep their outer stone borders off the route and away from one another', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { gardenPlots, gardenBeds } = await import('./js/gardens.js')
    const { walkingLine } = await import('./js/route.js')
    const town = await (await fetch('assets/town/town.json')).json()
    const { points, step } = walkingLine(town)
    const at = distance => {
      const i = Math.floor(distance/step)
      const [x,z] = points[i], [u,v] = points[i+1]
      return { x, z, yaw: Math.atan2(u-x,v-z) }
    }
    const trees = gardenPlots(town,town.squares)
    const beds = gardenBeds(town,town.squares,{ at, members: [] }, trees)
    const clear = beds.every(({x,z,radius},i) =>
      points.every(([u,v]) => Math.hypot(u-x,v-z) > radius + 3.5) &&
      beds.slice(i+1).every(b => Math.hypot(b.x-x,b.z-z) >= radius + b.radius))
    const path = [[0,0],[120,0]]
    const lawn = { route: path, length: 120, roads: [], buildings: [] }
    const row = { at: d => ({ x: d, z: 0, yaw: Math.PI/2 }), members: [] }
    const sample = gardenBeds(lawn,[],row,[])
    const paved = gardenBeds(lawn,[[[0,-34],[120,-34],[120,34],[0,34]]],row,[])
    return { clear, names: [...new Set(beds.map(b => b.name))].sort(), open: sample.length, paved: paved.length }
  })
  expect(result.names).toEqual(['Cipresso','Lavanda','Papaveri','Roseto'])
  expect(result.clear).toBe(true)
  expect(result.open).toBeGreaterThan(0)
  expect(result.paved).toBe(0)
})

test('shops fit open bays and the two hanging parts hold still while paused', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene, PerspectiveCamera } = await import('./vendor/three.module.min.js')
    const { openShops, shopSites } = await import('./js/market.js')
    const wall = { a: [33, 5], dx: 231, dz: 0, nx: 0, nz: -1,
      len: 231, bays: 70, start: 0, g0: 3.6 }
    const route = { walls: [wall], at: x => ({ x, z: 0 }), length: 308,
      indoors: () => false, members: [] }
    const sites = shopSites(route)
    const blocked = shopSites({ ...route, indoors: () => true })
    const occupied = shopSites({ ...route, members: [{ x: 148, z: 4, radius: 118 }] })
    const scene = new Scene()
    const draw = await openShops(scene, sites)
    const camera = new PerspectiveCamera(55, 1, .05, 120)
    const shop = scene.children[0]
    camera.position.set(sites[0].x, 2, 0)
    camera.lookAt(shop.position)
    const pose = dt => {
      draw(dt, camera)
      return shop.children.slice(0, 2).map(child => child.quaternion.clone())
    }
    const start = pose(0)
    const visible = shop.visible
    const moving = pose(.31)
    const held = pose(0)
    camera.position.z = 8
    draw(.1, camera)
    return {
      count: new Set(sites.map(s => s.design)).size,
      blocked: blocked.length + occupied.length,
      animated: moving.every((value, i) => value.angleTo(start[i]) > .0001),
      paused: held.every((value, i) => value.equals(moving[i])),
      visible, hidden: !shop.visible,
    }
  })
  expect(result).toEqual({ count: 4, blocked: 0, animated: true, paused: true, visible: true, hidden: true })
})

test('the guide plants each walking step and lifts clear of slopes when running', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const poses = await page.evaluate(async () => {
    const { Scene, Vector3 } = await import('./vendor/three.module.min.js')
    const { createGuide, WALK, RUN } = await import('./js/guide.js')
    const { ground, cuts } = await import('./js/grade.js')
    const scene = new Scene()
    const { person, animate, plant, ready } = createGuide(scene)
    await ready
    const boots = []
    person.traverse(part => {
      if (part.isMesh && part.userData.name?.startsWith('Boot')) boots.push(part)
    })
    if (boots.length !== 2) throw Error('Expected two boots')
    const p = new Vector3()
    function gap(boot) {
      const points = boot.geometry.attributes.position
      let min = Infinity
      for (let i = 0; i < points.count; i++) {
        p.fromBufferAttribute(points, i).applyMatrix4(boot.matrixWorld)
        min = Math.min(min, p.y - ground(p.x, p.z) - .057)
      }
      return min
    }
    return [0, WALK, RUN].map(speed => {
      const samples = []
      for (let i = 0; i < 300; i++) {
        const d = cuts[i % cuts.length]
        const x = -.8*d, z = .6*d, y = ground(x,z)
        person.position.set(x, y+.057, z)
        person.rotation.y = i*.061
        animate(speed, 1/60, false)
        plant(y)
        scene.updateMatrixWorld(true)
        samples.push(Math.min(...boots.map(gap)))
      }
      return { min: Math.min(...samples), max: Math.max(...samples) }
    })
  })
  for (const pose of poses) expect(pose.min).toBeGreaterThan(-.005)
  expect(poses[0].max).toBeLessThan(.005)
  expect(poses[1].max).toBeLessThan(.005)
  expect(poses[2].max).toBeGreaterThan(.04)
})

test('the street lights only the glass, preserves shop windows and returns to daylight', async ({ page }) => {
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene, PerspectiveCamera, Matrix4 } = await import('./vendor/three.module.min.js')
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { mountFacades } = await import('./js/facades.js')
    const { lightStreet } = await import('./js/lanterns.js')
    const piazza = await new GLTFLoader().loadAsync('assets/stage/piazza.glb')
    const scene = new Scene()
    const walls = [1, 4].map((colour, i) => ({
      a: [-26.4 + i*26.4, 0], dx: 26.4, dz: 0, nx: 0, nz: 1, len: 26.4, bays: 8,
      h: 12.9, base: 0, g0: 3.6, floors: 3, colour, start: 0, upper: 0,
    }))
    const route = { walls, indoors: () => false, length: 1, at: () => ({ x: 0, z: 4 }) }
    const shop = { x: -26.4 + 1.5*3.3, z: 0 }
    const draw = mountFacades(scene, piazza.scene.getObjectByName('Prospetti'), route,
      { mx: 400, mz: 400 }, [shop])
    const lamps = lightStreet(scene)
    const camera = new PerspectiveCamera(80, 2, .1, 90)
    camera.position.set(0, 6, 24)
    const paint = name => scene.getObjectByName(name).geometry.attributes.color.array.slice()
    const names = ['FinestraLuce', 'PalazzoWindowLuce', 'DavanzaleLuce', 'Applique', 'PortaVerde', 'Finestra']
    const sample = t => { draw(camera, t); lamps(t, camera); return names.map(paint) }
    const day = sample(0)
    const dusk = sample(1)
    const morning = sample(0)
    const matrix = new Matrix4()
    const windows = scene.getObjectByName('Bottega')
    return {
      shop: Array.from({ length: windows.count }, (_, i) => {
        windows.getMatrixAt(i, matrix)
        return Math.abs(matrix.elements[12] - shop.x) < .001
      }).some(Boolean),
      doors: ['PortaVerde', 'PortaNobile', 'Portone'].map(n => scene.getObjectByName(n).count),
      lit: dusk.map((colors, i) => colors.filter((c, j) => c > day[i][j]).length / 3),
      restored: morning.every((colors, i) => colors.every((c, j) => c === day[i][j])),
    }
  })
  expect(result).toEqual({ shop: true, doors: [2, 2, 4], lit: [24, 24, 24, 12, 0, 0], restored: true })
})
