import { test, expect } from '@playwright/test'
import { flight } from '../public/game/js/flight.js'

const game = '/game/index.html'
const errors = new WeakMap()

test.beforeEach(async ({ page }) => {
  const messages = []
  errors.set(page, messages)
  page.on('pageerror', error => messages.push(error.message))
  await page.route('**/api/**', route => route.abort())
  await page.route('**/rag.json', route => route.fulfill({ json: {} }))
  await page.emulateMedia({ reducedMotion: 'reduce' })
})

test.afterEach(async ({ page }) => expect(errors.get(page)).toEqual([]))

async function seek(page, index) {
  const film = page.locator('.cinema')
  await film.locator('summary').click()
  await film.locator('li button').nth(index).click()
  await expect(film.locator('.film-scene')).toContainText((index + 1) + ' / 5')
  await expect.poll(() => film.locator('video').evaluate(v => Math.floor(v.currentTime / 6))).toBe(index)
}

for (const lang of ['en', 'it']) {
  test(`switch reels and captions on demand in ${lang}`, async ({ page }) => {
    const mobile = lang === 'it'
    const requests = []
    page.on('request', req => {
      if (/\.(mp4|vtt)$/.test(req.url())) requests.push(req.url())
    })
    await page.setViewportSize(mobile ? { width: 360, height: 740 } : { width: 1340, height: 860 })
    await page.goto(game)
    await page.locator('[data-lang=' + lang + ']').click()
    const film = page.locator('.cinema')
    const video = film.locator('video')
    await video.evaluate(v => { v.muted = true })
    expect(requests).toEqual([])
    await page.locator('.film-open').click()
    const cues = () => video.evaluate(v => Array.from(v.textTracks, track => track.cues?.length))
    await video.evaluate((v, lang) => {
      for (const track of v.textTracks) track.mode = track.language === lang ? 'showing' : 'hidden'
    }, lang)
    await expect.poll(cues).toEqual([10, 10])
    expect(requests.some(url => url.includes('/flight'))).toBe(false)
    await film.locator('.film-switch').click()
    await expect(film.locator('#film-title')).toHaveText(flight.title[lang])
    await expect(film.locator('.length')).toHaveText('0:30')
    await expect(video).toHaveAttribute('src', 'assets/stage/flight' + (mobile ? '-small' : '') + '.mp4')
    await expect.poll(() => video.evaluate(v => Math.round(v.duration))).toBe(30)
    await expect.poll(() => video.evaluate(v => v.currentTime)).toBeGreaterThan(.1)
    await expect.poll(cues).toEqual([9, 9])
    await expect.poll(() => video.evaluate(v => Array.from(v.textTracks).find(t => t.mode === 'showing')?.language)).toBe(lang)
    for (const i of [4, 2, 0]) {
      await seek(page, i)
      await expect(film.locator('.film-scene')).toContainText(flight.scenes[i].label[lang])
    }
    await film.locator('.film-switch').click()
    await expect(film.locator('.length')).toHaveText('0:36')
    await expect.poll(cues).toEqual([10, 10])
    await expect(film.locator('.film-scene')).toContainText('1 / 6')
    await page.keyboard.press('Escape')
    await expect(video).not.toHaveAttribute('src')
    await expect(page.locator('.film-open')).toBeFocused()
  })
}

test('fly to all five map stops, including the first costume choice and repeat visits', async ({ page }) => {
  await page.goto(game + '#corteo')
  await page.locator('.cinema video').evaluate(v => { v.muted = true })
  await page.locator('.film-open').click()
  await page.locator('.film-switch').click()
  const labels = ['Venanzio', 'Palazzo Ducale', 'Cathedral', 'Santa Maria in Via', 'Rocca Borgesca']
  for (const i of [2, 0, 3, 1, 4]) {
    if (i !== 2) {
      await page.locator('.xp-place').click()
      await page.locator('.xp-film').click()
      await expect(page.locator('.xp-stops')).toBeHidden()
    }
    await expect(page.locator('.cinema')).toBeVisible()
    await expect(page.locator('.cinema .visit')).toContainText('Walk here')
    await seek(page, i)
    await page.locator('.cinema .visit').click()
    if (i === 2) await page.locator('[data-avatar="3"]').click()
    await expect(page.locator('.xp-label')).toContainText(labels[i])
    await expect(page.locator('.xp .veil')).not.toHaveClass(/\bon\b/)
    await expect(page.locator('.cinema video')).not.toHaveAttribute('src')
  }
  await page.locator('.xp-place').click()
  await page.locator('.xp-film').click()
  await page.keyboard.press('Escape')
  await expect(page.locator('.xp-place')).toBeFocused()
  await expect(page.locator('.xp-label')).toContainText('Rocca')
  await page.locator('.xp-exit').click()
  await expect(page).toHaveURL(/#corteo$/)
})

test('the guide links back to a story when both WebGL and the film are unavailable', async ({ page }) => {
  await page.addInitScript(() => {
    const getContext = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (name, ...args) {
      return name.includes('webgl') ? null : getContext.call(this, name, ...args)
    }
  })
  await page.route('**/*.mp4', route => route.abort())
  await page.goto(game)
  await page.locator('.film-open').click()
  await page.locator('.film-switch').click()
  const film = page.locator('.cinema')
  await expect(film.locator('.film-error')).toBeVisible()
  await expect(film.locator('.visit')).toContainText('Explore scene')
  await film.locator('summary').click()
  await expect(film.locator('li p').nth(3)).toContainText('runners')
  await film.locator('li button').nth(3).click()
  await expect(page).toHaveURL(/#corsa$/)
  await expect(page.locator('[data-go="3"]')).toBeFocused()
})

test('film controls stay within reach on a tablet and a landscape phone', async ({ page }) => {
  await page.setViewportSize({ width: 785, height: 656 })
  await page.goto(game)
  await page.locator('[data-lang=it]').click()
  const film = page.locator('.cinema')
  await film.locator('video').evaluate(v => { v.muted = true })
  await page.locator('.film-open').click()
  await film.locator('.film-switch').click()
  await expect(film.locator('#film-title')).toHaveText(flight.title.it)
  await film.locator('summary').click()
  await film.locator('.film-switch').click()
  await expect(film.locator('.length')).toHaveText('0:36')
  await page.setViewportSize({ width: 568, height: 320 })
  await expect.poll(() => film.evaluate(d => d.scrollWidth - d.clientWidth)).toBeLessThanOrEqual(1)
  await film.locator('.film-switch').click()
  await expect(film.locator('#film-title')).toHaveText(flight.title.it)
  await film.locator('.return').click()
  await expect(film).toBeHidden()
})

for (const name of ['palio', 'flight']) {
  test('a direct link to ' + name + ' stays quiet and preserves the story address', async ({ page }) => {
    const requests = []
    page.on('request', request => {
      if (/\.(mp4|vtt)$/.test(request.url())) requests.push(request.url())
    })
    await page.goto('/game/?walk=street&film=' + name + '#corteo')
    const film = page.locator('.cinema')
    const video = film.locator('video')
    const cover = film.locator('.reel-cover')
    await expect(cover).toBeFocused()
    await expect(cover).toHaveAccessibleName('Play film')
    await expect(video).not.toHaveAttribute('src')
    await expect(film.locator('.length')).toHaveText(name === 'flight' ? '0:30' : '0:36')
    expect(requests).toEqual([])
    await video.evaluate(v => { v.muted = true })
    if (name === 'flight') await seek(page, 3)
    else await page.keyboard.press('Enter')
    await expect(cover).toBeHidden()
    await expect.poll(() => video.evaluate(v => v.currentTime)).toBeGreaterThan(name === 'flight' ? 18 : 0)
    await film.locator('.film-switch').click()
    await expect(page).toHaveURL(new RegExp('film=' + (name === 'palio' ? 'flight' : 'palio') + '#corteo$'))
    await page.keyboard.press('Escape')
    await expect(page).toHaveURL(/\/game\/(?:index\.html)?\?walk=street#corteo$/)
    await expect(page.locator('.film-open')).toBeFocused()
    await expect(page.locator('[data-go="2"]')).toHaveAttribute('aria-current', 'step')
  })
}
