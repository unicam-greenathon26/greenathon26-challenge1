import { test, expect } from '@playwright/test'
import { SECTIONS } from '../public/game/js/content.js'

test('all Blender sets decode with synchronized joints, finite poses and looping actions', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html')
  const longer = ['navata', 'palazzo', 'duomo', 'santamaria', 'rocca']
  const ids = [...SECTIONS.map(section => section.id), 'piazza', 'festa', ...longer, 'guide']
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
      const mixer = id === 'guide' ? new AnimationMixer(root) : playSet(model).mixer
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
  const expected = ids.flatMap(id => (id === 'guide' ? ['idle', 'walk', 'run'] : [id]).map(name => ({
    id, name, seconds: id === 'guide' ? 4 : longer.includes(id) ? 8 : 6,
    moving: true, returns: true, aligned: true,
  })))
  expect(rows).toEqual(expected)
})
