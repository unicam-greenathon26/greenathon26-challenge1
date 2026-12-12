import { test, expect } from '@playwright/test'

const choose = (page, name) => page.getByRole('button', { name, exact: true })
const current = (page, sky) => expect(page.locator('.landscape img.lit'))
  .toHaveAttribute('src', '/panorama/' + sky + '.webp')

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
})

test('the first screen loads one painting and waits for a scroll to fetch the photos', async ({ page }) => {
  const requests = []
  page.on('request', request => {
    const file = new URL(request.url()).pathname
    if (file.startsWith('/panorama/') || file.endsWith('.jpg')) requests.push(file)
  })
  await page.addInitScript(() => {
    if (location.search === '?save') Object.defineProperty(navigator, 'connection', { value: { saveData: true } })
    else sessionStorage.setItem('camerino-landscape', 'night/paused')
  })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/?save')
  await current(page, 'sunset')
  await page.locator('.landscape .lit').evaluate(img => img.decode())
  await page.goto('/')
  await current(page, 'night')
  await page.locator('.landscape .lit').evaluate(img => img.decode())
  expect(requests).toEqual(['/panorama/sunset.webp', '/panorama/night.webp'])
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect(page.locator('.air')).toBeVisible()
  expect(requests).not.toContain('/panorama/swift.webp')
  await choose(page, 'Morning').click()
  await current(page, 'day')
  await expect.poll(() => requests).toContain('/panorama/swift.webp')
  await page.locator('#places').evaluate(el => el.scrollIntoView({ behavior: 'instant' }))
  await expect(page.locator('.arch img.shown')).toHaveCount(4)
  expect(requests.filter(path => path.endsWith('.jpg'))).toHaveLength(4)
})

test('a late picture can never replace a more recent choice', async ({ page }) => {
  let release
  const wait = new Promise(resolve => { release = resolve })
  await page.route('**/panorama/night.webp', async route => {
    await wait
    await route.continue()
  })
  await page.goto('/')
  await choose(page, 'Night').click()
  await expect(choose(page, 'Night')).toHaveAttribute('aria-busy', 'true')
  await current(page, 'sunset')
  await choose(page, 'Morning').click()
  await current(page, 'day')
  release()
  await page.locator('img[src="/panorama/night.webp"]').evaluate(i => i.decode())
  await current(page, 'day')
  await choose(page, 'Night').click()
  await current(page, 'night')
})

test('a missing picture keeps the last view and can be retried', async ({ page }) => {
  await page.route('**/panorama/day.webp', route => route.abort(), { times: 1 })
  await page.goto('/')
  await choose(page, 'Morning').click()
  await expect(page.locator('.daylight [role=status]')).toContainText('Morning')
  await current(page, 'sunset')
  await choose(page, 'Morning').click()
  await current(page, 'day')
  await expect(page.locator('.daylight [role=status]')).toHaveCount(0)
})
