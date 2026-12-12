import { test, expect } from '@playwright/test'
import { SECTIONS } from '../public/game/js/content.js'

const game = '/game/index.html'
const chapter = (page, index) => expect(page.locator('body')).toHaveAttribute('data-section', SECTIONS[index].id)
const active = (page) => page.locator('.panel.is-on')
const errors = new WeakMap()

test.beforeEach(async ({ page }) => {
  const messages = []
  errors.set(page, messages)
  page.on('pageerror', e => messages.push(e.message))
  await page.route('**/api/**', route => route.abort())
  await page.route('**/api/stats', route => route.fulfill({ json: { ready: true } }))
  await page.route('**/rag.json', route => route.fulfill({ json: {} }))
  await page.emulateMedia({ reducedMotion: 'reduce' })
})

test.afterEach(async ({ page }) => expect(errors.get(page)).toEqual([]))

async function withoutGL(page) {
  await page.addInitScript(() => {
    const getContext = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (name, ...args) {
      return name.includes('webgl') ? null : getContext.call(this, name, ...args)
    }
  })
}

test('all six scenes and the evidence trail work without WebGL', async ({ page }) => {
  await withoutGL(page)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(game)
  await expect(page.locator('body')).toHaveClass(/no-gl/)
  await expect(page.locator('.turntable')).toBeHidden()
  await expect(page.locator('.explore-top')).toBeHidden()
  for (const [i, section] of SECTIONS.entries()) {
    await chapter(page, i)
    await expect(active(page).locator('.title')).toHaveText(section.title.en)
    await expect(page.locator('.rail button[aria-current=step]')).toHaveAttribute('data-go', String(i))
    await expect.poll(() => page.locator('.poster').evaluate(img => img.complete && img.naturalWidth)).toBeGreaterThan(500)
    await active(page).locator('[data-open=facts]').click()
    await expect(page.locator('.sheet[open] .facts li')).toHaveCount(section.facts.length)
    await page.keyboard.press('Escape')
    await expect(page.locator('.sheet[open]')).toHaveCount(0)
    if (section.photos?.length) {
      await active(page).locator('[data-open=photos]').click()
      await expect(page.locator('.photos img')).toHaveCount(section.photos.length)
      await expect.poll(() => page.locator('.photos img').first().evaluate(img => img.naturalWidth)).toBeGreaterThan(100)
      await page.locator('dialog.sheet[open] .sheet-close').click()
    }
    await page.locator('.pager .next').click()
  }
  await chapter(page, 0)
  await expect(page.locator('.pager .prev')).toBeDisabled()
})

test('links, keyboard navigation, scroll and language changes keep the same stop', async ({ page }) => {
  await withoutGL(page)
  await page.goto(game + '#corsa')
  await chapter(page, 3)
  await page.keyboard.press('ArrowRight')
  await chapter(page, 4)
  await expect(page).toHaveURL(/#spada$/)
  await page.reload()
  await chapter(page, 4)
  await page.locator('[data-go="5"]').click()
  await page.locator('#ask-q').fill('Pip?')
  await page.locator('[data-lang=it]').click()
  await chapter(page, 5)
  await expect(page.locator('#ask-q')).toHaveValue('Pip?')
  await expect(active(page).locator('.title')).toHaveText(SECTIONS[5].title.it)
  await page.evaluate(() => window.scrollTo(0, innerHeight))
  await chapter(page, 1)
  await expect(page).toHaveURL(/#vigilia$/)
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('lang', 'it')
  await chapter(page, 1)
})

test('the archive shows a verdict and expandable sources, even on a narrow phone', async ({ page }) => {
  await withoutGL(page)
  await page.setViewportSize({ width: 320, height: 642 })
  const source = { source_title: 'Programme', url: 'https://example.org/programme' }
  const claim = { status: 'GREEN', text: 'Example sentence.', supporting: [source, source] }
  await page.route('**/api/ask', route => route.fulfill({ json: { verification: { claims: [claim] } } }))
  await page.goto(game + '#archivio')
  await page.locator('#ask-q').fill('A'.repeat(160))
  await page.locator('#ask-q').press('Enter')
  await expect(page.locator('.claims .green')).toBeVisible()
  await expect(page.locator('.claim')).toHaveText(claim.text)
  await expect(page.locator('.srcs')).toBeHidden()
  await page.locator('.evidence summary').click()
  await expect(page.locator('.srcs a')).toHaveAttribute('href', source.url)
  expect(await page.locator('.sheet[open] .sheet-body').evaluate(el => el.scrollWidth <= el.clientWidth)).toBeTruthy()
  await page.keyboard.press('Escape')
  await expect(page.locator('#ask-q')).toBeFocused()
})

test('the 3D stage respects pause and supports keyboard rotation, zoom and returning focus', async ({ page }) => {
  await page.setViewportSize({ width: 1100, height: 740 })
  await page.goto(game + '#vigilia')
  await chapter(page, 1)
  await expect(page.locator('.showcase.playing')).toBeVisible({ timeout: 10000 })
  await expect(page.locator('.motion')).toHaveAccessibleName('Play animation')
  await expect(page.locator('.clouds i').first()).toHaveCSS('animation-name', 'none')
  await page.emulateMedia({ reducedMotion: 'no-preference' })
  await expect(page.locator('.clouds i').first()).toHaveCSS('animation-play-state', 'paused')
  await page.locator('#world').press('ArrowRight')
  await chapter(page, 1)
  await page.locator('.expand').click()
  const zoom = page.getByRole('slider', { name: 'Zoom' })
  await expect(zoom).toBeVisible()
  await page.keyboard.press('=')
  await expect(zoom).toHaveValue('1.21')
  await page.keyboard.press('Escape')
  await expect(page.locator('.expand')).toBeFocused()
  await page.locator('.motion').click()
  await expect(page.locator('.motion')).toHaveAccessibleName('Pause animation')
  await page.locator('.spin').click()
  await page.locator('.motion').click()
  await expect(page.locator('body')).toHaveClass(/still/)
  for (const [i] of SECTIONS.entries()) {
    await page.locator(`[data-go="${i}"]`).click()
    await chapter(page, i)
    await expect(page.locator('.showcase.playing')).toBeVisible()
  }
})

test('the town walk, basilica, map and costume picker return to the original chapter', async ({ page }) => {
  await page.setViewportSize({ width: 1152, height: 720 })
  await page.goto(game + '#corteo')
  await page.locator('.explore-top').click()
  await page.locator('[data-avatar="2"]').click()
  const ready = page.locator('.explore .veil:not(.on)')
  await expect(ready).toBeAttached({ timeout: 10000 })
  await expect(page.locator('.xp-label')).toContainText('Venanzio')
  await page.locator('.xp-act').click()
  await expect(page.locator('.showcase.inside')).toBeVisible({ timeout: 10000 })
  await expect(page.locator('.xp-close')).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(ready).toBeAttached()
  await expect(page.locator('.xp-place')).toBeVisible()
  await page.locator('.xp-who').click()
  await expect(page.locator('[data-avatar="2"]')).toHaveAttribute('aria-pressed', 'true')
  await page.locator('[data-avatar="4"]').click()
  await page.locator('.xp-place').click()
  await expect(page.locator('.xp-plan svg')).toBeVisible()
  await expect(page.locator('[data-jump]')).toHaveCount(9)
  await page.locator('[data-jump="8"]').click()
  await expect(ready).toBeAttached()
  await expect(page.locator('.xp-label')).toContainText('Rocca')
  await page.locator('.xp-exit').click()
  await expect(page.locator('.explore-top')).toBeFocused()
  await chapter(page, 2)
  await expect(page).toHaveURL(/#corteo$/)
})

test('three landmark models support rotating, zooming and leaving at phone size', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(game + '#archivio')
  await page.locator('.explore-top').click()
  await page.locator('[data-avatar="1"]').click()
  const ready = page.locator('.explore .veil:not(.on)')
  await expect(ready).toBeAttached({ timeout: 10000 })
  for (const [stop, label] of [[4, 'Palazzo Ducale'], [6, 'Santa Maria in Via'], [8, 'Rocca Borgesca']]) {
    await page.locator('.xp-place').click()
    await page.locator(`[data-jump="${stop}"]`).click()
    await expect(ready).toBeAttached()
    await page.locator('.xp-act').click()
    await expect(page.locator('.showcase.exhibit')).toBeVisible()
    await expect(page.locator('.xp-guide')).toHaveAttribute('href', /^https:\/\/turismo\.comune\.camerino\.mc\.it\//)
    const expand = page.locator('.exhibit .expand')
    await expect(expand).toBeInViewport()
    await page.locator('.exhibit .spin').click()
    await expand.click()
    await expect(page.locator('.focus-view[open]')).toHaveAccessibleName(label)
    await expect(page.locator('.magnification input')).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(expand).toBeFocused()
    await page.locator('.xp-close').click()
    await expect(ready).toBeAttached()
    await expect(page.locator('.showcase.exhibit')).toHaveCount(0)
    await expect(page.locator('.xp-label')).toHaveText(label)
  }
  await page.locator('.xp-exit').click()
  await chapter(page, 5)
  await expect(page.locator('.showcase.playing')).toBeVisible()
})
