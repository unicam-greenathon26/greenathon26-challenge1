import { test, expect } from '@playwright/test'

const scroll = (page, selector) => page.locator(selector).evaluate(node => {
  node.scrollIntoView({ block: 'center', behavior: 'instant' })
})
const assets = page => {
  const requests = []
  page.on('request', request => {
    const path = new URL(request.url()).pathname
    if (path.startsWith('/panorama/book')) requests.push(path)
  })
  return requests
}

test.beforeEach(async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'no-preference' })
})

test('the invitation stays below the fold and links to the game and quiet flight cover', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  const media = assets(page)
  await page.setViewportSize({ width: 320, height: 640 })
  await page.goto('/')
  await page.evaluate(() => document.fonts.ready)
  expect(media).toEqual([])
  await scroll(page, '#pip')
  const book = page.locator('#pip')
  await expect(book.getByRole('heading', { name: 'Meet Pip.' })).toBeVisible()
  await expect.poll(() => book.locator('img').evaluate(i => i.naturalWidth)).toBe(1280)
  expect(media).toEqual(['/panorama/book-open.webp'])
  await expect(book.locator('video')).not.toHaveAttribute('src', /.+/)
  await expect(book.locator('.edition')).toHaveCSS('white-space','nowrap')
  await expect.poll(() => page.evaluate(() => document.body.scrollWidth)).toBe(320)
  const play = book.getByRole('link', { name: 'Play with Pip' })
  await expect(play).toHaveAttribute('href','/game/index.html')
  await book.getByRole('link', { name: /Watch Pip fly/ }).click()
  await expect(page).toHaveURL(/\/game\/(?:index\.html)?\?film=flight$/)
  await expect(page.locator('.cinema')).toBeVisible()
  await expect(page.locator('.cinema video')).not.toHaveAttribute('src', /.+/)
  await page.goBack()
  await play.click()
  await expect(page).toHaveURL(/\/game\/index.html(#camerino)?$/)
  await expect(page.locator('.film-open')).toBeVisible()
})

test('a paused landscape, Save-Data and slow connections all keep the open book', async ({ page }) => {
  const media = assets(page)
  await page.addInitScript(() => {
    const value = new URLSearchParams(location.search).get('connection')
    if (value) Object.defineProperty(navigator,'connection',{
      value: { effectiveType: value, saveData: value==='save' },
    })
  })
  for (const reason of ['save','2g','slow-2g','paused']) {
    await page.goto('/?connection='+reason)
    if (reason==='paused') await page.getByRole('button', { name: 'Pause landscape animation' }).click()
    await scroll(page, '#pip')
    await expect(page.locator('#pip img')).toHaveAttribute('src','/panorama/book-open.webp')
    await expect(page.getByRole('button', { name: 'Play pop-up book' })).toBeVisible()
  }
  expect(media.every(path => path.endsWith('open.webp'))).toBe(true)
})

test('a missing movie leaves the illustration and both destinations', async ({ page }) => {
  await page.route('**/panorama/book*.mp4', route => route.abort())
  await page.goto('/')
  await scroll(page, '#pip')
  const book = page.locator('#pip')
  await expect(book.locator('img')).toHaveAttribute('src','/panorama/book-open.webp')
  await expect(book.getByRole('link')).toHaveCount(2)
  await expect(book.getByRole('button')).toHaveCount(0)
})
