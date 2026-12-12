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
