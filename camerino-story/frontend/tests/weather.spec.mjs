import { test, expect } from '@playwright/test'

const watchAir = page => {
  const requests = []
  page.on('request', request => {
    if (request.url().endsWith('/panorama/air.webp')) requests.push(request)
  })
  return requests
}

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
})

test('the towers and five wind layers share a crop and a single motion switch', async ({ page }) => {
  const requests = watchAir(page)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  const layers = page.locator('.air i')
  const state = () => layers.evaluateAll(nodes => [...new Set(nodes.map(i => getComputedStyle(i).animationPlayState))])
  expect(requests).toHaveLength(0)
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(layers).toHaveCount(5)
  await expect.poll(() => requests.length).toBe(1)
  await expect.poll(state).toEqual(['running'])
  await page.getByRole('button', { name: 'Pause landscape animation' }).click()
  await expect.poll(state).toEqual(['paused'])
  const cycles = await layers.evaluateAll(nodes => nodes.map(i => {
    const css = getComputedStyle(i)
    return [parseFloat(css.animationDuration), css.maskPosition.endsWith('100%')]
  }))
  expect(new Set(cycles.map(([t]) => t)).size).toBe(5)
  expect(cycles.filter(([,fog]) => fog)).toHaveLength(3)
  for (const [width, height] of [[390,844],[1280,800],[1920,720]]) {
    await page.setViewportSize({ width, height })
    const error = await page.evaluate(() => {
      const wind = document.querySelector('.air').getBoundingClientRect()
      const light = document.querySelector('.hillside').getBoundingClientRect()
      return Math.max(...['x','y','width','height'].map(k => Math.abs(wind[k]-light[k])))
    })
    expect(error).toBeLessThan(1)
  }
  await page.getByRole('button', { name: 'Night', exact: true }).click()
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect.poll(state).toEqual(['running'])
  await page.locator('#places').evaluate(el => el.scrollIntoView({ behavior: 'instant' }))
  await expect.poll(state).toEqual(['paused'])
  expect(requests).toHaveLength(1)
})

test('a saved pause, 2G and Save-Data skip the weather download', async ({ page }) => {
  const requests = watchAir(page)
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.addInitScript(() => {
    const reason = location.search.slice(1)
    if (reason === 'pause') sessionStorage.setItem('camerino-landscape', 'night/paused')
    else Object.defineProperty(navigator, 'connection', {
      value: { effectiveType: reason, saveData: reason === 'save' },
    })
  })
  for (const reason of ['slow-2g', '2g', 'save', 'pause']) {
    await page.goto('/?' + reason)
    await expect(page.locator('.landscape img.lit')).toBeVisible()
    await expect(page.locator('.air')).toHaveCount(0)
  }
  expect(requests).toHaveLength(0)
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect.poll(() => requests.length).toBe(1)
})
