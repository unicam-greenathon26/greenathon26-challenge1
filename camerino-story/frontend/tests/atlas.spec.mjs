import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

const pins = JSON.parse(readFileSync(new URL('../src/atlas-pins.json', import.meta.url)))
const open = async page => {
  await page.evaluate(() => document.getElementById('map').scrollIntoView({ block: 'center', behavior: 'instant' }))
  await expect.poll(() => page.locator('#map img').first().evaluate(img => img.naturalWidth)).toBeGreaterThan(0)
}

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
})

test('camera labels and clickable dots align across rotations, including small landscape phones', async ({ page }) => {
  const requests = []
  page.on('request', r => { if (r.url().includes('/atlas/')) requests.push(r.url()) })
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/')
  await page.evaluate(() => document.fonts.ready)
  expect(requests).toEqual([])
  await page.getByRole('link', { name: 'Map', exact: true }).click()
  for (const [width, height, layout] of [
    [1440,900,'wide'], [761,620,'wide'], [760,840,'tall'], [390,844,'tall'],
    [320,568,'tall'], [568,320,'wide'], [844,390,'wide'],
  ]) {
    await page.setViewportSize({ width, height })
    await open(page)
    const map = page.locator('#map')
    await expect(map.locator('img')).toHaveAttribute('src', '/atlas/'+layout+'/town.webp')
    await expect(map.locator('[data-site]')).toHaveCount(6)
    const faults = await map.evaluate((section, points) => {
      const errors = []
      const panel = section.querySelector('.relief').getBoundingClientRect()
      if (document.documentElement.scrollWidth > innerWidth) errors.push('horizontal overflow')
      for (const button of section.querySelectorAll('[data-site]')) {
        const name = button.dataset.site
        const rect = button.getBoundingClientRect()
        if (rect.height < 44 || rect.left < panel.left || rect.top < panel.top ||
            rect.right > panel.right || rect.bottom > panel.bottom) errors.push(name+' label')
        const dot = button.querySelector('.spot').getBoundingClientRect()
        const [u,v] = points[name]
        const x = panel.left + u*panel.width/100
        const y = panel.top + v*panel.height/100
        if (Math.hypot(dot.left+dot.width/2-x,dot.top+dot.height/2-y) > 1) errors.push(name+' projection')
        for (const target of [dot, rect]) {
          const cx = target.left+target.width/2, cy = target.top+target.height/2
          if (cy < 0 || cy > innerHeight) continue
          if (!button.contains(document.elementFromPoint(cx,cy))) errors.push(name+' covered')
        }
      }
      return errors
    }, pins[layout])
    expect(faults, width+' × '+height).toEqual([])
  }
  expect(requests.every(path => path.endsWith('town.webp'))).toBe(true)
})

test('the six stills work without motion and keyboard focus returns to the chosen pin', async ({ page, browserName }) => {
  const movies = []
  page.on('request', r => { if (r.url().endsWith('.mp4')) movies.push(r.url()) })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  await open(page)
  const map = page.locator('#map')
  for (const id of Object.keys(pins.tall)) {
    const pin = map.locator('[data-site="'+id+'"]')
    await pin.click()
    await expect(map.locator('.detail.loaded')).toHaveAttribute('src', '/atlas/tall/'+id+'.webp')
    await expect(map.locator('#model-title')).toBeFocused()
    // WebKit on macOS uses Option-Tab to include native buttons by default.
    const allControls = process.platform === 'darwin' && browserName === 'webkit'
    await page.keyboard.press(allControls ? 'Alt+Tab' : 'Tab')
    await expect(map.locator('.ask-map')).toBeFocused()
    await page.keyboard.press('Escape')
    await expect(pin).toBeFocused()
  }
  await map.locator('[data-site=venanzio]').click()
  await page.keyboard.press('ArrowLeft')
  await expect(map.locator('.detail.loaded')).toHaveAttribute('src', '/atlas/tall/rocca.webp')
  await page.keyboard.press('ArrowRight')
  await expect(map.locator('.detail.loaded')).toHaveAttribute('src', '/atlas/tall/venanzio.webp')
  expect(movies).toEqual([])
})

test('map questions use the story mode and keep the kids-only archive rule', async ({ page }) => {
  let searches = 0
  await page.route('**/api/story/start', r => r.fulfill({ status: 502 }))
  await page.route('**/api/search?**', r => {
    searches++
    return r.fulfill({ json: { hits: [{ source_title: 'Town archive', text: 'Square', scores: { rerank: .94 } }] } })
  })
  for (const mode of ['adult','kids']) {
    await page.goto('/?mode='+mode)
    await open(page)
    await page.locator('[data-site=cavour]').click()
    const body = page.waitForRequest('**/api/story/start')
    await page.locator('.ask-map').click()
    expect((await body).postDataJSON()).toEqual({ question: 'What can I see in Piazza Cavour?', mode })
    if (mode === 'adult') await expect(page.locator('.passage')).toHaveText('Square')
    else await expect(page.getByRole('alert')).toContainText('unavailable')
    expect(searches).toBe(1)
  }
})

test('only the chosen camera plays, then yields to its sharp still', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.setViewportSize({ width: 1280, height: 800 })
  const media = new Set()
  page.on('request', r => { if (r.url().endsWith('.mp4')) media.add(new URL(r.url()).pathname) })
  await page.goto('/')
  await open(page)
  const map = page.locator('#map')
  expect(media.size).toBe(0)
  await map.locator('[data-site=cavour]').click()
  const movie = map.locator('video')
  await expect(movie).toHaveClass('playing')
  await expect.poll(() => movie.evaluate(v => v.currentTime)).toBeGreaterThan(.12)
  const data = await movie.evaluate(v => [v.muted,v.playsInline,v.duration,v.videoWidth,v.videoHeight])
  expect(data).toEqual([true,true,3,1584,720])
  await expect(movie).toHaveCount(0, { timeout: 7000 })
  await expect(map.locator('.detail.loaded')).toHaveAttribute('src', '/atlas/wide/cavour.webp')
  await map.getByRole('button', { name: 'Next landmark' }).click()
  await expect(map.locator('.detail.loaded')).toHaveAttribute('src', '/atlas/wide/francesco.webp')
  expect([...media]).toEqual(['/atlas/wide/cavour.mp4'])
})

test('camera loading can be skipped, interrupted or refused without losing the place', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto('/')
  await open(page)
  const map = page.locator('#map')
  const film = map.locator('video')
  for (const action of ['skip','reduce','error','rotate']) {
    await page.emulateMedia({ reducedMotion: 'no-preference' })
    if (action === 'error') await page.route('**/cavour.mp4', r => r.abort(), { times: 1 })
    await map.locator('[data-site=cavour]').click()
    if (action === 'skip') await map.getByRole('button', { name: 'Skip the camera move' }).click()
    if (action === 'reduce') {
      await expect(film).toHaveClass('playing')
      await page.emulateMedia({ reducedMotion: 'reduce' })
    }
    if (action === 'rotate') {
      await expect(film).toHaveClass('playing')
      await page.setViewportSize({ width: 390, height: 844 })
    }
    await expect(film).toHaveCount(0)
    await expect(map.locator('.detail.loaded')).toHaveAttribute('src',
      action === 'rotate' ? '/atlas/tall/cavour.webp' : '/atlas/wide/cavour.webp')
    await map.locator('.back').click()
  }
})

test('data saving leaves only the still and the question', async ({ page }) => {
  const movies = []
  page.on('request', r => { if (r.url().endsWith('.mp4')) movies.push(r.url()) })
  await page.addInitScript(() => Object.defineProperty(navigator, 'connection', { value: { saveData: true } }))
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto('/')
  await open(page)
  await page.locator('[data-site=cavour]').click()
  await expect(page.locator('#map .detail.loaded')).toBeVisible()
  await expect(page.locator('#map .ask-map')).toBeEnabled()
  expect(movies).toEqual([])
})

test('direct links and the archive Back button return to a still without replaying the journey', async ({ page }) => {
  const clips = []
  page.on('request', r => { if (r.url().endsWith('.mp4')) clips.push(r.url()) })
  await page.route('**/api/story/start', r => r.fulfill({ status: 502 }))
  await page.route('**/api/search?**', r => r.fulfill({ json: { hits: [] } }))
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto('/?mode=adult#map/cavour')
  const ask = page.locator('#map .ask-map')
  await expect(ask).toBeInViewport()
  await ask.click()
  await page.getByRole('button', { name: 'Back to map' }).click()
  await expect(ask).toBeInViewport()
  await expect(page.locator('#map .detail.loaded')).toHaveAttribute('src','/atlas/wide/cavour.webp')
  await expect(page).toHaveURL(/\?mode=adult#map\/cavour$/)
  await page.getByRole('button', { name: 'Next landmark' }).click()
  await expect(page).toHaveURL(/#map\/francesco$/)
  await page.reload()
  await expect(ask).toBeInViewport()
  await expect(page.locator('#model-title')).toHaveText('San Francesco')
  await page.locator('#map .back').click()
  await expect(page).toHaveURL(/#map$/)
  expect(clips).toEqual([])
})

test('small phones reach the town map even with stamps or unavailable fonts', async ({ page }) => {
  await page.route('**/*.woff2', route => route.abort())
  for (const [width, mode] of [[320, 'adult'], [375, 'adult'], [390, 'kids']]) {
    await page.setViewportSize({ width, height: 768 })
    await page.goto('/?mode=' + mode)
    await page.evaluate(() => document.fonts.ready)
    const nav = page.locator('.masthead')
    const link = nav.getByRole('link', { name: 'Map', exact: true })
    await expect(link).toBeInViewport({ ratio: 1 })
    await expect(nav.getByRole('link', { name: 'Kids' })).toBeInViewport({ ratio: 1 })
    if (mode === 'kids') await expect(nav.getByRole('button', { name: /My stamps/ })).toBeVisible()
    expect(await nav.evaluate(m => m.clientHeight)).toBeLessThan(90)
    await link.click()
    await expect(page).toHaveURL(/#map$/)
    await expect(page.locator('[data-site=cavour]')).toBeInViewport()
  }
})
