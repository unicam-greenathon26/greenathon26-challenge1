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


test('one silent play on approach with a real pause, offscreen hold and explicit replay', async ({ page }) => {
  await page.setViewportSize({ width: 1360, height: 850 })
  const media = assets(page)
  await page.goto('/')
  const video = page.locator('#pip video')
  const button = page.locator('#pip button')
  const clock = () => video.evaluate(v => v.currentTime)
  await page.evaluate(() => document.fonts.ready)
  expect(media).toEqual([])
  await scroll(page, '#map')
  await expect(page.locator('#map .relief')).toBeInViewport()
  await expect(video).not.toHaveAttribute('src', /.+/)
  await scroll(page, '#pip')
  await expect(video).toHaveAttribute('src', '/panorama/book.mp4')
  await expect(video).toHaveClass('revealed')
  expect(await video.evaluate(v => [v.muted,v.playsInline,v.duration,v.loop])).toEqual([true,true,8,false])
  await expect.poll(clock).toBeGreaterThan(.1)
  await scroll(page, '#home')
  await expect.poll(() => video.evaluate(v => v.paused)).toBe(true)
  const stopped = await clock()
  await scroll(page, '#pip')
  await expect.poll(clock).toBeGreaterThan(stopped+.08)
  await button.click()
  await expect(button).toHaveAccessibleName('Play pop-up book')
  await scroll(page, '#home')
  await expect(video).not.toBeInViewport()
  await scroll(page, '#pip')
  await expect(video).toBeInViewport()
  await expect.poll(() => video.evaluate(v => v.paused)).toBe(true)
  await button.click()
  await expect(button).toHaveAccessibleName('Pause pop-up book')
  await video.evaluate(v => { v.currentTime = v.duration-.4 })
  await expect(button).toHaveAccessibleName('Replay pop-up book')
  await expect.poll(() => video.evaluate(v => v.ended)).toBe(true)
  await scroll(page, '#home')
  await scroll(page, '#pip')
  await expect(button).toHaveAccessibleName('Replay pop-up book')
  await button.click()
  await expect.poll(clock).toBeLessThan(3)
  await expect.poll(clock).toBeGreaterThan(.06)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await expect.poll(() => video.evaluate(v => v.paused)).toBe(true)
})

test('the mobile clip waits for a deliberate play when autoplay is denied', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.addInitScript(() => {
    const play = HTMLMediaElement.prototype.play
    HTMLMediaElement.prototype.play = function() {
      if (this.closest('#pip') && !this.dataset.denied) {
        this.dataset.denied = 'true'
        return Promise.reject(new DOMException('Autoplay off','NotAllowedError'))
      }
      return play.call(this)
    }
  })
  await page.goto('/')
  await scroll(page,'#pip')
  const video = page.locator('#pip video')
  await expect(video).toHaveAttribute('src', '/panorama/book-small.mp4')
  await expect(page.locator('#pip img')).toHaveAttribute('src', '/panorama/book-open.webp')
  await expect(video).not.toHaveClass('revealed')
  await page.getByRole('button', { name: 'Play pop-up book' }).click()
  await expect(video).toHaveClass('revealed')
  await expect.poll(() => video.evaluate(v => v.currentTime)).toBeGreaterThan(.07)
})


test('a tall map view does not start a second camera on the page', async ({ page }) => {
  const media = assets(page)
  for (const [width,height] of [[412,915],[820,1180],[1024,1366]]) {
    await page.setViewportSize({ width, height })
    await page.goto('/')
    await page.evaluate(async () => {
      await document.fonts.ready
      document.querySelector('#map').scrollIntoView({ block: 'start', behavior: 'instant' })
    })
    await expect.poll(() => page.locator('#pip img').evaluate(i => i.naturalWidth)).toBe(1280)
    await expect(page.locator('#pip video')).not.toHaveAttribute('src', /.+/)
  }
  expect(media.filter(path => path.endsWith('.mp4'))).toEqual([])
})
