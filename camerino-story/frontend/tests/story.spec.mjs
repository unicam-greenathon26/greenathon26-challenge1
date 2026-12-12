import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

const sample = (name) => JSON.parse(readFileSync(new URL('../src/mocks/' + name + '.json', import.meta.url)))
const submit = async (page, q) => {
  await page.locator('#question').fill(q)
  await page.locator('#question').press('Enter')
}
const fits = async (page) => {
  await page.evaluate(() => document.fonts.ready)
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(page.viewportSize().width)
}

// No keys, location services or paid API calls are needed for these responses.
test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', (route) => route.abort())
  await page.emulateMedia({ reducedMotion: 'reduce' })
})

test('the landscape changes by request and stills when motion is reduced', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Camerino' })).toBeVisible()
  await expect(page.locator('.panorama')).toHaveCSS('animation-name', 'none')
  for (const [label, name] of [['Night', 'night'], ['Morning', 'day'], ['Sunset', 'sunset']]) {
    const button = page.getByRole('button', { name: label, exact: true })
    await button.click()
    await expect(button).toHaveAttribute('aria-pressed', 'true')
    await expect(page.locator('.landscape img.lit')).toHaveAttribute('src', '/panorama/' + name + '.webp')
    await expect.poll(() => page.locator('.landscape img.lit').evaluate((img) => img.naturalWidth)).toBeGreaterThan(1000)
  }
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.getByRole('button', { name: 'Pause landscape animation' }).click()
  await expect(page.locator('.landscape')).toHaveCSS('animation-play-state', 'paused')
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect(page.locator('.landscape')).toHaveCSS('animation-play-state', 'running')
})

test('a denied location leaves the question field usable', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'geolocation', {
      value: { getCurrentPosition: (_, denied) => denied({ code: 1, PERMISSION_DENIED: 1 }) },
    })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Use my location' }).click()
  await expect(page.getByText(/Location access is off/)).toBeVisible()
  await expect(page.locator('#question')).toBeEnabled()
})

test('playback clears the shortcuts and denied location message on a short phone', async ({ page }) => {
  await page.setViewportSize({ width: 480, height: 300 })
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'geolocation', {
      value: { getCurrentPosition: (_, denied) => denied({ code: 1, PERMISSION_DENIED: 1 }) },
    })
  })
  await page.goto('/?mode=kids')
  await page.evaluate(() => document.fonts.ready)
  await page.locator('.shortcuts').evaluate(el => Promise.all(el.getAnimations().map(anim => anim.finished)))
  async function checkRow(selector) {
    const row = await page.locator(selector).boundingBox()
    for (const controls of ['.playback', '.times']) {
      const area = await page.locator(controls).boundingBox()
      expect(row.y + row.height).toBeLessThanOrEqual(area.y)
    }
  }
  await checkRow('.shortcuts')
  await page.getByRole('button', { name: 'Use my location' }).click()
  await expect(page.getByText(/Location access is off/)).toBeVisible()
  await checkRow('.location-error')
  await checkRow('.adult')
  await page.setViewportSize({ width: 568, height: 320 })
  await checkRow('.location-error')
  await checkRow('.adult')
})

test('photo, citations and additional answers fit on a small phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  const start = sample('start')
  const more = sample('ask')[0]
  start.section.images = [start.section.image, more.section.image]
  await page.route('**/api/story/start', (route) => route.fulfill({ json: start }))
  await page.route('**/api/story/*/ask', (route) => route.fulfill({ json: more }))
  await page.goto('/')
  await submit(page, start.place.name)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(start.place.name)
  await fits(page)
  await page.getByRole('button', { name: 'Next photo' }).click()
  await expect(page.locator('.photo-stage img.on')).toHaveAttribute('src', more.section.image.url)
  await page.locator('.cite').first().click()
  await expect(page.locator('.references .highlight')).toBeInViewport()
  await page.locator('#ask-input').fill('What else is nearby?')
  await page.locator('#ask-input').press('Enter')
  await expect(page.locator('.spread')).toHaveCount(2)
  await expect(page.locator('.spread').last().locator('.answer').first()).toBeVisible()
  await fits(page)
  await page.getByRole('button', { name: 'New question' }).click()
  await expect(page.locator('#question')).toBeVisible()
  await expect(page).not.toHaveURL(/story=/)
})

test('a no-answer response keeps the retry dialog accessible on short screens', async ({ page }) => {
  await page.setViewportSize({ width: 568, height: 320 })
  const start = sample('start')
  start.section.answered = false
  start.section.question = 'When is it open?'
  await page.route('**/api/story/start', (route) => route.fulfill({ json: start }))
  await page.goto('/')
  await submit(page, start.section.question)
  await expect(page.locator('#noanswer-input')).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.locator('#question')).toBeVisible()
  await fits(page)
})

test('story outage uses only matching archive passages and sends only the nearby name', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'geolocation', {
      value: { getCurrentPosition: (ok) => ok({ coords: { latitude: 43.137620, longitude: 13.073963 } }) },
    })
  })
  await page.route('**/api/story/start', (route) => route.fulfill({ status: 502, body: 'Provider response' }))
  const match = { source_title: 'Municipality', text: 'Example passage', scores: { rerank: .94 } }
  await page.route('**/api/search?**', (route) => route.fulfill({ json: {
    hits: [match, match, { ...match, text: 'Unrelated', scores: { rerank: .002 } }, { ...match, text: 'Scene', epistemic: ['scene_text'] }],
  } }))
  await page.goto('/')
  const search = page.waitForRequest('**/api/search?**')
  await page.getByRole('button', { name: 'Use my location' }).click()
  const query = new URL((await search).url()).searchParams
  expect(Object.fromEntries(query)).toEqual({ q: 'Basilica di San Venanzio', k: '10', collection: 'knowledge' })
  await expect(page.locator('.passage')).toHaveText(['Example passage'])
  await expect(page.getByText(/Story writing is unavailable/)).toBeVisible()
  await expect(page).not.toHaveURL(/story=/)
})

test('kids story requests do not fall back to unfiltered searches', async ({ page }) => {
  let searches = 0
  await page.route('**/api/search?**', (route) => { searches++; return route.abort() })
  await page.route('**/api/story/start', (route) => route.fulfill({ status: 502 }))
  await page.goto('/?mode=kids')
  await submit(page, 'Who lived here?')
  await expect(page.getByRole('alert')).toContainText('unavailable')
  expect(searches).toBe(0)
})

test('cancelling a slow search keeps the draft and discards late results', async ({ page }) => {
  const start = sample('start')
  let pending
  await page.route('**/api/story/start', route => { pending = route })
  await page.goto('/')
  const question = 'Where is the basilica?'
  await submit(page, question)
  await page.getByRole('button', { name: 'Cancel search' }).click()
  await expect(page.locator('#question')).toHaveValue(question)
  await pending.fulfill({ json: start })
  await page.route('**/api/story/start', route => route.fulfill({ json: { ...start, story_id: 'fresh' } }))
  await submit(page, 'Which hill?')
  await expect(page).toHaveURL(/story=fresh$/)
  await expect(page.locator('.spread')).toHaveCount(1)
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('the adult question switch also survives reloading a kids link', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 })
  await page.goto('/?mode=kids')
  const adult = page.getByRole('button', { name: 'Switch to adult questions' })
  await expect(adult).toBeVisible()
  await fits(page)
  await adult.click()
  await expect(page).toHaveURL(/mode=adult/)
  await page.reload()
  await expect(page.locator('#question')).toBeVisible()
  await expect(adult).toHaveCount(0)
  await fits(page)
})

test('the Varano photo opens its source caption and preserves the building name', async ({ page }) => {
  await page.route('**/api/story/start', route => route.fulfill({ status: 502 }))
  await page.route('**/api/search?**', route => route.fulfill({ json: { hits: [{
    source_title: 'Photographic archive', text: 'View of the *Palatium* from below.',
    scores: { rerank: .94 }, epistemic: ['caption'], lang: 'en',
  }] } }))
  await page.goto('/')
  await page.locator('.windows button').filter({ hasText: 'Rocca Varano' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('What can I see from the road below Rocca Varano?')
  await expect(page.locator('article .kicker')).toContainText('Photo caption')
  await expect(page.locator('.passage')).toHaveText('View of the Palatium from below.')
  await expect(page.locator('.passage em')).toHaveText('Palatium')
  await expect(page.getByRole('img', { name: /Rocca Varano/ })).toBeVisible()
})

test('the chosen landscape survives a question, a cancellation and a reload', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.setViewportSize({ width: 320, height: 568 })
  await page.route('**/api/story/start', () => {})
  await page.goto('/')
  const night = page.getByRole('button', { name: 'Night', exact: true })
  const pause = page.getByRole('button', { name: 'Pause landscape animation' })
  await expect(night).toBeInViewport({ ratio: 1 })
  await expect(pause).toBeInViewport({ ratio: 1 })
  await night.click()
  await pause.click()
  await submit(page, 'Camerino after dark')
  await expect(page.locator('.waiting')).toHaveCSS('background-image', /night\.webp/)
  await expect(page.locator('.compass')).toHaveCSS('animation-name', 'none')
  await page.getByRole('button', { name: 'Cancel search' }).click()
  await expect(night).toHaveAttribute('aria-pressed', 'true')
  await page.reload()
  await expect(night).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('.landscape')).toHaveCSS('animation-play-state', 'paused')
  await expect(page.getByRole('button', { name: 'Play soundscape' })).toHaveAttribute('aria-pressed', 'false')
})

test('light stays aligned with the panorama crop and respects pause, visibility and daylight', async ({ page }) => {
  await page.goto('/')
  const hill = page.locator('.hillside')
  const room = hill.locator('.windows g').first()
  const star = hill.locator('.glint').first()
  await expect(hill).toBeHidden()
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(room).toHaveCSS('animation-play-state', 'running')
  await expect(star).toHaveCSS('animation-play-state', 'paused')
  await page.getByRole('button', { name: 'Pause landscape animation' }).click()
  await expect(room).toHaveCSS('animation-play-state', 'paused')
  await page.locator('.landscape img.lit').evaluate(img => img.decode())
  for (const [width, height] of [[390,844],[1280,800],[1920,720]]) {
    await page.setViewportSize({ width, height })
    // The overlay should cover the full painting even if one edge is cropped.
    const delta = await hill.evaluate(svg => {
      const img = document.querySelector('.landscape img.lit')
      const box = img.getBoundingClientRect()
      const [x,y] = getComputedStyle(img).objectPosition.split(' ').map(value => parseFloat(value) / 100)
      const scale = Math.max(box.width / img.naturalWidth, box.height / img.naturalHeight)
      const w = img.naturalWidth * scale, h = img.naturalHeight * scale
      const light = svg.getBoundingClientRect()
      return Math.max(Math.abs(light.width-w), Math.abs(light.height-h),
        Math.abs(box.x+(box.width-w)*x-light.x), Math.abs(box.y+(box.height-h)*y-light.y))
    })
    expect(delta).toBeLessThan(1)
  }
  await page.getByRole('button', { name: 'Night', exact: true }).click()
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect(star).toHaveCSS('animation-play-state', 'running')
  await expect(room).toHaveCSS('animation-play-state', 'paused')
  await page.locator('.scroll-to').click()
  await expect(star).toHaveCSS('animation-play-state', 'paused')
})
