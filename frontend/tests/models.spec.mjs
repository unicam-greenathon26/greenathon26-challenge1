import { test, expect } from '@playwright/test'
import { SECTIONS } from '../public/game/js/content.js'

test('all Blender sets decode with synchronized joints, finite poses and looping actions', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html')
  const longer = ['navata', 'palazzo', 'duomo', 'santamaria', 'rocca']
  const actions = { guide: ['idle', 'walk', 'run'], pip: ['idle', 'flight'] }
  const ids = [...SECTIONS.map(section => section.id), 'piazza', 'festa', ...longer, ...Object.keys(actions)]
  const rows = await page.evaluate(async names => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { AnimationMixer } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const loader = new GLTFLoader()
    const clips = []
    for (const id of names) {
      const model = await loader.loadAsync('assets/stage/' + id + '.glb')
      if (!model.asset.generator.includes('Blender')) throw Error('Unexpected exporter for ' + id)
      const root = model.scene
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
        mixer.clipAction(clip).play()
        mixer.setTime(0)
        const first = pose()
        mixer.setTime(.371)
        const moving = pose().some((value, i) => Math.abs(value - first[i]) > .001)
        mixer.setTime(clip.duration)
        const returns = pose().every((value, i) => Math.abs(value - first[i]) < .0001)
        const aligned = clip.tracks.every(track => track.times[0] === 0 &&
          Math.abs(track.times.at(-1) - clip.duration) < .001 && track.validate())
        clips.push({ id, name: clip.name, seconds: Math.round(clip.duration * 1000) / 1000, moving, returns, aligned })
      }
    }
    return clips
  }, ids)
  const expected = ids.flatMap(id => (actions[id] ?? [id]).map(name => ({
    id, name, seconds: actions[id] ? 4 : longer.includes(id) ? 8 : 6,
    moving: true, returns: true, aligned: true,
  })))
  expect(rows).toEqual(expected)
})

test('street landmarks load on approach, preserve the stage shadows and respect pause', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.goto('/game/index.html')
  const result = await page.evaluate(async () => {
    const { Scene } = await import('./vendor/three.module.min.js')
    const { shadow } = await import('./js/contact.js')
    const { welcomeCrowds } = await import('./js/festa.js')
    const { cathedral, entrance, sanctuary } = await import('./js/landmarks.js')
    const scene = new Scene()
    const sample = shadow(1, 1, .5)
    const plane = sample.geometry.attributes.position
    const before = plane.array.slice()
    const people = welcomeCrowds(scene, [{ x: 0, z: 0, design: 'Rosa', yaw: 0, scale: 1, radius: .5 }])
    const square = cathedral(scene)
    const church = sanctuary(scene, { mx: 0, mz: 0, nx: 0, nz: 1 }, { x: 0, z: 0 })
    square(0, entrance)
    church(0, { x: 0, z: 0 })
    await people
    const find = name => scene.getObjectByName(name)
    for (let i = 0; i < 100 && !(find('Campana') && find('Santuario')); i++) {
      await new Promise(resolve => setTimeout(resolve, 30))
    }
    const bell = find('Campana')
    const rest = bell.quaternion.clone()
    square(.62, entrance)
    const swung = !rest.equals(bell.quaternion)
    const pose = bell.quaternion.clone()
    square(0, entrance)
    const paused = pose.equals(bell.quaternion)
    square(.1, { x: 0, z: 0 })
    return {
      stable: before.every((v, i) => plane.array[i] === v),
      swung, paused, hidden: !find('Duomo').visible, sanctuary: !!find('Santuario'),
      tabletop: !!find('Pip') || !!find('Piccione'),
    }
  })
  expect(result).toEqual({ stable: true, swung: true, paused: true, hidden: true, sanctuary: true, tabletop: false })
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
