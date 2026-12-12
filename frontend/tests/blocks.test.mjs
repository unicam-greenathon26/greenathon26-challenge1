import { test } from 'node:test'
import assert from 'node:assert/strict'
import { BufferGeometry, DirectionalLight, Float32BufferAttribute, Mesh, PerspectiveCamera }
  from '../public/game/vendor/three.module.min.js'
import { streetBlocks } from '../public/game/js/blocks.js'

function strip(blocks, shadows) {
  const geo = new BufferGeometry()
  const points = [0, 40, 80].flatMap(x => [x - 1, 0, -6, x + 1, 0, -6, x, 2, -6])
  geo.setAttribute('position', new Float32BufferAttribute(points, 3))
  const mesh = new Mesh(geo)
  mesh.castShadow = shadows
  blocks.track(mesh)
  return geo
}

test('world-space static draws follow the camera while retaining shadow casters in order', () => {
  const blocks = streetBlocks()
  const walls = strip(blocks, true)
  const paving = strip(blocks, false)
  const camera = new PerspectiveCamera(55, 1, .1, 150)
  const sun = new DirectionalLight()
  const visible = geo => Array.from(geo.index.array.slice(0, geo.drawRange.count))
  const aim = x => {
    sun.position.set(x, 6, 0)
    sun.target.position.set(x, 1, -6)
    sun.target.updateMatrixWorld()
  }
  aim(80)
  blocks.draw(camera, sun)
  assert.deepEqual(visible(walls), [0, 1, 2, 6, 7, 8])
  assert.deepEqual(visible(paving), [0, 1, 2])
  const version = walls.index.version
  blocks.draw(camera, sun)
  assert.equal(walls.index.version, version)
  camera.position.x = 40
  blocks.draw(camera, sun)
  assert.deepEqual(visible(paving), [3, 4, 5])
  assert.deepEqual(visible(walls), [3, 4, 5, 6, 7, 8])
  aim(0)
  blocks.draw(camera, sun)
  assert.deepEqual(visible(walls), [0, 1, 2, 3, 4, 5])
  camera.position.x = -100
  blocks.draw(camera, sun)
  assert.deepEqual(visible(paving), [])
  assert.deepEqual(visible(walls), [0, 1, 2])
})
