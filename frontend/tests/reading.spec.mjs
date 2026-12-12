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

test('select the actual prop and drag its leaf without answering an I spy clue', async ({ page }) => {
  const errors = []
  page.on('pageerror', err => errors.push(err.message))
  await page.setViewportSize({ width: 1200, height: 800 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto(game)
  const canvas = page.locator('#world')
  await expect(page.locator('.showcase.playing')).toBeVisible()
  const rect = await canvas.boundingBox()
  await page.mouse.click(rect.x + rect.width * .47, rect.y + rect.height * .68)
  const book = page.locator(room)
  await expect(book).toHaveAttribute('data-render','live')
  const leaf = await book.locator('.book-stage').boundingBox()
  const x = t => leaf.x + leaf.width*t, y = leaf.y + leaf.height/2
  await page.mouse.move(x(.74), y)
  await page.mouse.down()
  await page.mouse.move(x(.26), y, { steps: 8 })
  await page.mouse.up()
  await expect(book.locator('.book-number')).toHaveText('Pages 3 – 4')
  await page.keyboard.press('Escape')
  await expect(canvas).toBeFocused()
  await page.locator('.expand').click()
  await canvas.press('Enter')
  await expect(book).toHaveAttribute('data-render','live')
  await expect(page.locator('.focus-view')).toHaveJSProperty('open',true)
  await page.keyboard.press('Escape')
  await expect(page.locator('.focus-view #world')).toBeFocused()
  await page.keyboard.press('Escape')
  await page.locator('.spy').click()
  await page.locator('.hint').click()
  const mark = page.locator('.spy-marker')
  await expect(mark).toBeVisible()
  const target = await mark.boundingBox()
  await page.mouse.click(target.x + target.width/2, target.y + target.height/2)
  await expect(page.locator('.riddle-next')).toBeVisible()
  await expect(book).toBeHidden()
  await page.keyboard.press('Escape')
  await expect(page.locator('.showcase.playing')).toBeVisible()
  await canvas.press('Enter')
  await expect(book).toHaveAttribute('data-render','live')
  expect(errors).toEqual([])
})

test('read all the illustrated stills on a phone without WebGL', async ({ page }) => {
  await page.addInitScript(() => {
    const original = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function(type) {
      return type.startsWith('webgl') ? null : original.apply(this, arguments)
    }
  })
  await page.setViewportSize({ width: 320, height: 568 })
  const downloads = []
  page.on('request', r => { if (/spread-\d\.webp/.test(r.url())) downloads.push(r.url().split('/').pop()) })
  await page.goto(game)
  await expect(page.locator('.read-book')).toBeVisible()
  expect(downloads).toEqual([])
  await page.locator('.read-book').click()
  await expect(page.locator(room)).toHaveAttribute('data-render','still')
  const art = page.locator('.book-stage img')
  for (let k=1; k<=3; k++) {
    await expect(art).toHaveAttribute('src', new RegExp('spread-' + k + '\\.webp$'))
    await art.evaluate(img => img.decode())
    expect(await art.evaluate(img => img.naturalWidth)).toBe(1440)
    if (k<3) await page.locator('.book-next').click()
  }
  expect(downloads).toEqual(['spread-1.webp','spread-2.webp','spread-3.webp'])
  await page.locator('.book-next').click()
  await expect(page.locator('.book-number')).toHaveText('Pages 1 – 2')
  await page.locator('.reading-room .return').click()
  await expect(page.locator('.read-book')).toBeFocused()
})

test('a late archive can only mount in the current reading session', async ({ page }) => {
  const unexpected = []
  page.on('pageerror', err => unexpected.push(err.message))
  await page.emulateMedia({ reducedMotion: 'reduce' })
  let release
  const gate = new Promise(resolve => { release = resolve })
  await page.route('**/archivio.glb', async route => {
    await gate
    await route.continue()
  })
  await page.goto(game)
  const book = page.locator(room)
  const open = page.locator('.read-book')
  await open.click()
  await expect(book).toHaveAttribute('data-render', 'waiting')
  await page.keyboard.press('Escape')
  await expect(open).toBeFocused()
  await open.click()
  await page.keyboard.press('End')
  const still = book.locator('img')
  await expect(still).toHaveAttribute('src', /spread-3\.webp$/)
  await still.evaluate(img => img.decode())
  await expect(still).toBeVisible()
  release()
  await expect(book).toHaveAttribute('data-render', 'live')
  await expect(book.locator('#world')).toBeVisible()
  await expect(still).toBeHidden()
  await expect(book.locator('.book-number')).toHaveText('Pages 5 – 6')
  await page.keyboard.press('Escape')
  await expect(page.locator('.showcase.playing #world')).toBeVisible()
  await expect(open).toBeFocused()
  expect(unexpected).toEqual([])
})

test('a finger can hold an actual Blender page halfway, then resume the archive at its old time', async ({ page }) => {
  await page.goto(game)
  await expect(page.locator('.showcase.playing')).toBeVisible()
  await page.evaluate(async () => {
    const { AnimationMixer } = await import('./vendor/three.module.min.js')
    const original = AnimationMixer.prototype.setTime
    const frames = window.turns = []
    AnimationMixer.prototype.setTime = function(t) {
      frames.push({ before: this.time, frame: 24*t, home: !!this.getRoot().getObjectByName('Open_book') })
      return original.call(this, t)
    }
  })
  await page.locator('.read-book').click()
  const book = page.locator(room)
  await expect(book).toHaveAttribute('data-render', 'live')
  const rect = await book.locator('.book-stage').boundingBox()
  const x = fraction => rect.x + fraction*rect.width
  const y = rect.y + rect.height/2
  await page.mouse.move(x(.76), y)
  await page.mouse.down()
  await page.mouse.move(x(.54), y, { steps: 7 })
  await page.waitForFunction(() => Math.abs(window.turns.at(-1)?.frame - 16) < .5)
  await expect(book.locator('.book-number')).toHaveText('Pages 1 – 2')
  await page.mouse.up()
  await expect(book.locator('.book-number')).toHaveText('Pages 3 – 4')
  await page.waitForFunction(() => window.turns.at(-1)?.frame === 30)
  await page.keyboard.press('Escape')
  await expect(page.locator('.showcase.playing #world')).toBeVisible()
  const samples = await page.evaluate(() => window.turns)
  expect(samples[0].frame).toBe(2)
  expect(samples.slice(0,-1).every(p => !p.home)).toBe(true)
  expect(samples.at(-1).home).toBe(true)
  expect(samples.at(-1).frame).toBeCloseTo(samples[0].before*24, 5)
})
