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
