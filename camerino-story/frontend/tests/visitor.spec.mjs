import { test, expect } from '@playwright/test'

test('the morning visitor lands on the last letter and shares the landscape controls', async ({ page }) => {
  const requests = []
  page.on('request', r => { if (r.url().endsWith('/panorama/papilio.avif')) requests.push(r) })
  await page.route('**/api/**', route => route.abort())
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await page.goto('/')
  const wing = page.locator('#town > span:last-child .swallowtail')
  const animation = () => wing.evaluate(node => node.getAnimations().filter(a => a.animationName).map(a => a.playState))
  await expect(page.locator('.swift').first()).toBeVisible()
  expect(requests).toHaveLength(0)
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.getByRole('button', { name: 'Morning', exact: true }).click()
  await expect(page.locator('.panorama.day')).toHaveCount(1)
  await expect(wing).toHaveCount(0)
  expect(requests).toHaveLength(0)
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(wing).toBeVisible()
  await expect.poll(() => requests.length).toBe(1)
  await expect.poll(animation).toEqual(['running', 'running', 'running'])
  await page.getByRole('button', { name: 'Pause landscape animation' }).click()
  await expect.poll(animation).toEqual(['paused', 'paused', 'paused'])

  const result = await wing.evaluate(async node => {
    const css = getComputedStyle(node)
    const sheet = new Image()
    sheet.src = css.backgroundImage.match(/url\(["']?(.*?)["']?\)/)[1]
    await sheet.decode()
    const keys = node.getAnimations().filter(a => a.animationName)
    const tiles = []
    const path = []
    for (let frame = 0; frame <= 192; frame++) {
      for (const a of keys) a.currentTime = (frame + .5) * 1000 / 24
      const x = parseFloat(css.backgroundPositionX) * 15 / 100
      const y = parseFloat(css.backgroundPositionY) * 11 / 100
      tiles.push(Math.round(x) + 16 * Math.round(y))
      const transform = new DOMMatrixReadOnly(css.transform)
      path.push([transform.e, transform.f])
    }
    return { tiles, path, width: sheet.naturalWidth, height: sheet.naturalHeight }
  })
  expect([result.width, result.height]).toEqual([136 * 16, 136 * 12])
  expect(result.tiles).toEqual(Array.from({ length: 193 }, (_, i) => i % 192))
  expect(result.path[0]).toEqual([0, 0])
  expect(result.path[96][1]).toBeLessThan(-25)
  expect(result.path.at(-1)).toEqual(result.path[0])
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await page.getByRole('button', { name: 'Sunset', exact: true }).click()
  await expect.poll(animation).toEqual(['paused', 'paused', 'paused'])
  await expect(wing).toHaveCSS('opacity', '0')
  await page.getByRole('button', { name: 'Morning', exact: true }).click()
  await expect.poll(animation).toEqual(['running', 'running', 'running'])
  await page.locator('#places').evaluate(el => el.scrollIntoView({ behavior: 'instant' }))
  await expect.poll(animation).toEqual(['paused', 'paused', 'paused'])
  expect(requests).toHaveLength(1)
})
