import { test, expect } from '@playwright/test'
import { views } from '../public/game/js/lens.js'

const ready = '.explore .veil:not(.on)'
const bar = '.focus-view .viewpoints'
const slider = '.magnification input'
const errors = new WeakMap()

test.use({ hasTouch: true })
test.beforeEach(async ({ page }) => {
  const unexpected = []
  errors.set(page, unexpected)
  page.on('pageerror', e => unexpected.push(e.message))
  await page.route('**/api/**', route => route.abort())
  await page.route('**/api/stats', route => route.fulfill({ json: { ready: true } }))
  await page.route('**/rag.json', route => route.fulfill({ json: {} }))
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html#corsa')
  // Observe the actual camera, including the hierarchy transform imported from Blender.
  await page.evaluate(async () => {
    const { Scene, Vector3 } = await import('./vendor/three.module.min.js')
    const before = Scene.prototype.onBeforeRender
    Scene.prototype.onBeforeRender = function (renderer, scene, camera, ...args) {
      if (camera.fov === 26 && renderer.domElement.id === 'world') {
        window.project = (point) => {
          const pivot = typeof point === 'string'
            ? scene.getObjectByName(point).getWorldPosition(new Vector3())
            : new Vector3(...point)
          const { x, y, z } = pivot.project(camera)
          return [x, y, z]
        }
      }
      before.call(this, renderer, scene, camera, ...args)
    }
  })
})

test.afterEach(async ({ page }) => expect(errors.get(page)).toEqual([]))

async function open(page, stop) {
  if (!await page.locator('.explore').count()) {
    await page.locator('.explore-top').click()
    await page.locator('[data-avatar="1"]').click()
  }
  await expect(page.locator(ready)).toBeAttached({ timeout: 12000 })
  await page.locator('.xp-place').click()
  await page.locator('[data-jump="' + stop + '"]').click()
  await expect(page.locator(ready)).toBeAttached()
  await page.locator('.xp-act').click()
  await page.locator('.exhibit .expand').click()
  await expect(page.locator(bar)).toBeVisible()
  await expect(page.locator(slider)).toHaveAttribute('max', '6')
  await expect(page.locator('[data-view=all]')).toHaveAttribute('aria-pressed', 'true')
}

async function centred(page, point) {
  await expect.poll(() => page.evaluate(pt => {
    const [x,y,z] = window.project(pt)
    return z>-1 && z<1 ? Math.hypot(x,y) : Infinity
  }, point)).toBeLessThan(.0001)
}

test('Italian landmark views centre the selected subject and preserve the chapter controls', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 })
  await page.locator('[data-lang=it]').click()
  for (const [stop,site] of [[4,'palazzo'], [5,'duomo'], [7,'santamaria'], [9,'rocca']]) {
    await open(page, stop)
    const buttons = page.locator(bar).getByRole('button')
    await expect(buttons).toHaveText(['Tutto', ...views[site].map(view => view.it)])
    for (const view of views[site]) {
      const button = page.locator('[data-view=' + view.key + ']')
      await expect(button).toBeInViewport({ ratio: .99 })
      await button.press('Enter')
      await expect(button).toHaveAttribute('aria-pressed', 'true')
      await expect(page.locator(slider)).toHaveValue(String(view.zoom))
      await centred(page, view.at ?? view.track)
    }
    await page.locator('#world').press('Home')
    await expect(page.locator('[data-view=all]')).toHaveAttribute('aria-pressed', 'true')
    await expect(page.locator(slider)).toHaveValue('1')
    await page.keyboard.press('Escape')
    await expect(page.locator('.exhibit .expand')).toBeFocused()
    await expect(page.locator(slider)).toHaveAttribute('max','2.4')
    await page.locator('.xp-close').click()
  }
  await page.locator('.xp-exit').click()
  await page.locator('.expand').click()
  await expect(page.locator(bar)).toHaveCount(0)
  await expect(page.locator(slider)).toHaveAttribute('max','2.4')
  await page.keyboard.press('Escape')
  await page.locator('.spy').click()
  await expect(page.locator('.riddle')).toBeVisible()
  await expect(page.locator(bar)).toHaveCount(0)
})

test('tap each tower, orbit the fountain and return to it after a screen rotation', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await open(page, 9)
  const tap = async point => {
    await centred(page, [0,1.69,0])
    const [x,y] = await page.evaluate(pt => window.project(pt), point)
    const rect = await page.locator('#world').boundingBox()
    await page.touchscreen.tap(rect.x + rect.width * (1+x)/2, rect.y + rect.height * (1-y)/2)
  }
  for (const side of [-1,1]) {
    const mark = [2.41*side, 1.32, -.77]
    await tap(mark)
    await expect(page.locator('[data-view=tower]')).toHaveAttribute('aria-pressed','true')
    await centred(page,mark)
    await page.locator('[data-view=all]').tap()
  }
  await tap([-.071,.94,1.23])
  await expect(page.locator('[data-view=fountain]')).toHaveAttribute('aria-pressed','true')
  await page.locator('#world').press('ArrowRight')
  await page.setViewportSize({ width: 844, height: 390 })
  await centred(page, views.rocca[0].at)
  await page.locator('[data-view=pip]').tap()
  await centred(page, views.rocca[2].at)
})

test('the swift stays centred once the moving camera catches it, including on pause', async ({ page }) => {
  await open(page, 7)
  await page.locator('[data-view=swift]').click()
  await centred(page, 'Swift')
  await page.locator('.exhibit .motion').click()
  const result = await page.evaluate(async () => {
    let drift = 0, heading = 0
    const initial = window.project([0,3.376,.27])
    for (let i=0; i<35; i++) {
      await new Promise(requestAnimationFrame)
      const [x,y] = window.project('Swift')
      drift = Math.max(drift,Math.hypot(x,y))
      const [cx,cy] = window.project([0,3.376,.27])
      heading = Math.max(heading,Math.hypot(cx-initial[0],cy-initial[1]))
    }
    return { drift, heading }
  })
  expect(result.drift).toBeLessThan(.0001)
  expect(result.heading).toBeGreaterThan(.03)
  await page.locator('.exhibit .motion').click()
  await centred(page,'Swift')
  await page.keyboard.press('Escape')
  await expect(page.locator('.exhibit .expand')).toBeFocused()
})
