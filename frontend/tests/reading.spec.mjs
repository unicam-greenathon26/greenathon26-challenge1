import { test, expect } from '@playwright/test'

const game = '/game/index.html#archivio'
const room = '.reading-room'

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
})

test('the three Blender spreads show all six panels in reading order, with the gold map intact', async ({ page }) => {
  await page.goto(game)
  const result = await page.evaluate(async () => {
    const { GLTFLoader } = await import('./vendor/three/addons/loaders/GLTFLoader.js')
    const { Vector3, Raycaster } = await import('./vendor/three.module.min.js')
    const { playSet } = await import('./js/miniature.js')
    const { stageFinish } = await import('./js/finishes.js')
    const { root, mixer } = playSet(await new GLTFLoader().loadAsync('assets/stage/archivio.glb'))
    stageFinish(true)(root)
    const book = root.getObjectByName('Open_book')
    const pages = [], bones = [], materials = new Set()
    book.traverse(obj => {
      if (obj.isSkinnedMesh) bones.push(obj.skeleton.bones.length)
      if (obj.material?.map) {
        pages.push(obj)
        materials.add(obj.material)
      }
    })
    const ids = [], sizes = []
    for (const { map, roughnessMap, metalnessMap } of materials) {
      sizes.push(map.image.width, map.image.height, metalnessMap.image.width, metalnessMap.image.height)
      if (roughnessMap !== metalnessMap) throw new Error('Unpaired metallic and roughness maps')
    }
    const ray = new Raycaster()
    for (const frame of [0,32,68,112,144]) {
      mixer.setTime(frame/24)
      root.updateMatrixWorld(true)
      for (const sheet of pages) if (sheet.isSkinnedMesh) sheet.computeBoundingSphere()
      ray.ray.direction.set(0,-1,0).transformDirection(book.matrixWorld)
      for (const side of [-1,1]) {
        const sample = (x,z) => {
          ray.ray.origin.set(side*.713+x, 2.4, z).applyMatrix4(book.matrixWorld)
          return ray.intersectObjects(pages, false)[0].uv
        }
        const tl = sample(-.31,-.27), br = sample(.31,.27)
        if (!(tl.x < br.x && tl.y < br.y)) throw new Error('Mirrored illustration')
        const id = Math.floor(tl.x*3) + 3*Math.floor(tl.y*2)
        if (id !== Math.floor(br.x*3) + 3*Math.floor(br.y*2)) throw new Error('Print crosses a seam')
        ids.push(id)
      }
    }
    return { ids, bones, sizes, panels: pages.length }
  })
  expect(result).toEqual({ ids:[0,1,2,3,4,5,2,3,0,1], bones:[20,20], sizes:[1800,1200,900,600], panels:4 })
})

test('rotate under the book and close on the original chapter, draft and motion setting', async ({ page }) => {
  const unexpected = []
  page.on('pageerror', err => unexpected.push(err.message))
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(game)
  await page.locator('[data-lang=it]').click()
  const ask = page.locator('#ask-q')
  await ask.fill('Dove vive Pip?')
  const book = page.locator(room)
  const open = page.locator('.read-book')
  await open.press('Enter')
  await expect(book).toHaveAttribute('data-render', 'live')
  await expect(book).toHaveAccessibleName('Il libro di Pip')
  await expect(book.locator('.return')).toBeFocused()
  await expect(book.locator('#world')).toBeVisible()
  await expect(book.locator('.book-back')).toBeDisabled()
  await page.keyboard.press('ArrowRight')
  await expect(book.locator('.book-number')).toHaveText('Pagine 3 – 4')
  await page.setViewportSize({ width: 844, height: 390 })
  await book.locator('.book-next').click()
  await expect(book.locator('.book-next')).toHaveText('Da capo')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.keyboard.press('Escape')
  await expect(open).toBeFocused()
  await expect(page.locator('.showcase.playing #world')).toBeVisible()
  await expect(ask).toHaveValue('Dove vive Pip?')
  await expect(page.locator('.motion')).toHaveAccessibleName('Avvia animazione')
  await expect(page).toHaveURL(/#archivio$/)
  await open.click()
  await expect(book.locator('.book-number')).toHaveText('Pagine 1 – 2')
  await book.locator('.return').click()
  await page.locator('.spy').click()
  await expect(page.locator('.riddle')).toBeVisible()
  await expect(page.locator('.focus-view #world')).toBeVisible()
  expect(unexpected).toEqual([])
})
