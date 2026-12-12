import { test, expect } from '@playwright/test'
import { SECTIONS } from '../public/game/js/content.js'

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.route('**/rag.json', route => route.fulfill({ json: {} }))
  await page.emulateMedia({ reducedMotion: 'reduce' })
})

for (const mobile of [false, true]) {
  const language = mobile ? 'it' : 'en'
  test(`play, caption and seek the ${language} film, then enter an interactive chapter`, async ({ page }) => {
    const media = []
    const errors = []
    page.on('request', request => {
      if (/\.(mp4|vtt)$/.test(request.url())) media.push(request.url())
    })
    page.on('pageerror', e => errors.push(e.message))
    await page.setViewportSize(mobile ? { width: 375, height: 812 } : { width: 1340, height: 860 })
    await page.goto('/game/index.html#corteo')
    await page.locator('[data-lang=' + language + ']').click()
    const launch = page.locator('.film-open')
    const film = page.locator('.cinema')
    const video = film.locator('video')
    await expect(launch).toHaveAccessibleName(mobile ? 'Guarda il film' : 'Watch film')
    await expect(film).toBeHidden()
    expect(media).toEqual([])
    // Silent playback allows timing checks on headless machines without speakers.
    await video.evaluate(v => { v.muted = true })
    await launch.click()
    await expect(film).toBeVisible()
    await expect(film.locator('.return')).toBeFocused()
    await expect(film.locator('#film-title')).toHaveText(mobile ? 'Pip e il Palio' : 'Pip and the Palio')
    await expect(video).toHaveAttribute('src', 'assets/stage/camerino-kids' + (mobile ? '-small' : '') + '.mp4')
    const info = await video.evaluate(async (v, lang) => {
      if (v.readyState < 1 && !v.error) await new Promise(resolve => {
        v.addEventListener('loadedmetadata', resolve, { once: true })
        v.addEventListener('error', resolve, { once: true })
      })
      for (const track of v.textTracks) track.mode = track.language === lang ? 'showing' : 'hidden'
      return { duration: Math.round(v.duration), width: v.videoWidth, error: v.error?.message }
    }, language)
    expect(info).toEqual({ duration: 36, width: mobile ? 960 : 1600, error: undefined })
    await expect.poll(() => video.evaluate(v => v.currentTime)).toBeGreaterThan(.1)
    await expect.poll(() => video.evaluate(v =>
      Array.from(v.textTracks, track => [track.language, track.cues?.length]))).toEqual([['en', 10], ['it', 10]])
    for (const i of [1, 5, 3]) {
      await film.locator('summary').click()
      await expect(film.locator('li')).toHaveCount(6)
      const link = film.locator('li button').nth(i)
      await expect(link).toContainText(SECTIONS[i].label[language])
      await link.click()
      await expect(link).toHaveAttribute('aria-current', 'step')
      await expect(film.locator('.film-scene')).toContainText(SECTIONS[i].label[language])
      await expect.poll(() => video.evaluate(v => Math.floor(v.currentTime / 6))).toBe(i)
      await expect.poll(() => video.evaluate(v => v.seeking)).toBe(false)
    }
    await film.locator('.visit').click()
    await expect(film).toBeHidden()
    await expect(page.locator('[data-go="3"]')).toBeFocused()
    await expect(page).toHaveURL(/#corsa$/)
    await expect(video).not.toHaveAttribute('src')
    await launch.click()
    await expect(film.locator('.film-scene')).toContainText('1 / 6')
    await page.keyboard.press('Escape')
    await expect(launch).toBeFocused()
    await expect(video).toHaveJSProperty('paused', true)
    expect(errors).toEqual([])
  })
}

test('scene descriptions and navigation still work when playback fails', async ({ page }) => {
  await page.route('**/*.mp4', route => route.abort())
  await page.goto('/game/index.html')
  await page.locator('.film-open').click()
  const film = page.locator('.cinema')
  await expect(film.locator('.film-error')).toBeVisible()
  await film.locator('summary').click()
  await expect(film.locator('li p').last()).toContainText('Pip')
  await film.locator('li button').last().click()
  await expect(page).toHaveURL(/#archivio$/)
  await expect(page.locator('[data-go="5"]')).toBeFocused()
})

test('finishing a film leaves its last stop available until replay', async ({ page }) => {
  await page.goto('/game/')
  const film = page.locator('.cinema')
  const video = film.locator('video')
  const cover = film.locator('.reel-cover')
  await video.evaluate(v => { v.muted = true })
  await page.locator('.film-open').click()
  for (const [label, final] of [['1 / 6', '6 / 6'], ['1 / 5', '5 / 5']]) {
    if (final === '5 / 5') await film.locator('.film-switch').click()
    await expect.poll(() => video.evaluate(v => v.currentTime)).toBeGreaterThan(0)
    await video.focus()
    await video.evaluate(v => { v.currentTime = v.duration - .18 })
    await expect(cover).toBeVisible()
    await expect(cover).toBeFocused()
    await expect(cover).toHaveAccessibleName('Watch again')
    await expect(film.locator('.film-scene')).toContainText(final)
    await page.keyboard.press('Enter')
    await expect(cover).toBeHidden()
    await expect(film.locator('.film-scene')).toContainText(label)
    await expect.poll(() => video.evaluate(v => !v.paused && v.currentTime > 0 && v.currentTime < 6)).toBe(true)
  }
  await page.keyboard.press('Escape')
  await expect(video).not.toHaveAttribute('src')
})
