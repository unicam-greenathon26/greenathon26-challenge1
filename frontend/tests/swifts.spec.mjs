import { test, expect } from '@playwright/test'

test('the two sky flocks share one Cycles sheet, advance all 192 frames and stop at night', async ({ page }) => {
  await page.route('**/api/**', route => route.abort())
  const requests = []
  page.on('request', request => { if (request.url().endsWith('/panorama/swift.webp')) requests.push(request) })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  const wing = page.locator('.swift').first()
  const states = () => wing.evaluate(node => node.getAnimations().map(anim => anim.playState))
  await expect(wing).toBeHidden()
  expect(requests).toHaveLength(0)
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(wing).toBeVisible()
  await expect.poll(() => requests.length).toBe(1)
  await page.getByRole('button', { name: 'Pause landscape animation' }).click()
  await expect.poll(states).toEqual(['paused', 'paused', 'paused'])
  const film = await wing.evaluate(node => {
    const animations = node.getAnimations()
    const style = getComputedStyle(node)
    const cells = []
    // Seek within the second loop so even the longest phase offset stays positive.
    for (let frame = 0; frame <= 192; frame++) {
      for (const a of animations) a.currentTime = 8000 + a.effect.getTiming().delay + (frame + .5) * 1000 / 24
      const x = parseFloat(style.backgroundPositionX) * 15 / 100
      const y = parseFloat(style.backgroundPositionY) * 11 / 100
      cells.push(Math.round(x) + 16 * Math.round(y))
    }
    return cells
  })
  expect(film).toEqual(Array.from({ length: 193 }, (_, i) => i % 192))
  await page.getByRole('button', { name: 'Play landscape animation' }).click()
  await expect.poll(states).toEqual(['running', 'running', 'running'])
  await page.getByRole('button', { name: 'Night', exact: true }).click()
  await expect.poll(states).toEqual(['paused', 'paused', 'paused'])
  expect(requests).toHaveLength(1)
})
