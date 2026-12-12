import { test, expect } from '@playwright/test'
import { clues } from '../public/game/js/clues.js'
import { SECTIONS } from '../public/game/js/content.js'

const game = '/game/index.html'
const errors = new WeakMap()

test.beforeEach(async ({ page }) => {
  const messages = []
  errors.set(page, messages)
  page.on('pageerror', e => messages.push(e.message))
  await page.route('**/api/**', route => route.abort())
  await page.route('**/rag.json', route => route.fulfill({ json: {} }))
  await page.emulateMedia({ reducedMotion: 'reduce' })
})
test.afterEach(async ({ page }) => expect(errors.get(page)).toEqual([]))

test.describe('finger-sized clues', () => {
  test.use({ hasTouch: true, viewport: { width: 375, height: 812 }, deviceScaleFactor: 2 })
  test('each hint follows a real, tappable part and all six return to the same chapter', async ({ page }) => {
    await page.goto(game + '#corsa')
    await page.locator('.spy').tap()
    for (let i = 0; i < SECTIONS.length; i++) {
      const chapter = SECTIONS[(i + 3) % SECTIONS.length]
      const clue = clues[chapter.id]
      await expect(page.locator('.focus-view')).toHaveAccessibleName(clue.question.en)
      await expect(page.locator('.riddle-count')).toContainText((i + 1) + ' / 6')
      await page.locator('.hint').tap()
      const marker = page.locator('.spy-marker')
      await expect(marker).toBeVisible()
      // The marker passes pointer events through to the WebGL canvas.
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
      const { x, y, width, height } = await marker.boundingBox()
      await page.touchscreen.tap(x + width / 2, y + height / 2)
      await expect(page.locator('.riddle-tip')).toHaveText(clue.story.en)
      await expect(marker).toBeHidden()
      await expect(page.locator('.riddle-next')).toBeFocused()
      if (i === SECTIONS.length - 1) {
        await expect(page.locator('.showcase.awarded')).toBeVisible()
        await expect(page.locator('#world')).toHaveAccessibleName(/six gold stars/)
        await page.locator('#world').press('ArrowRight')
      } else {
        expect(await page.evaluate(() => performance.getEntriesByName(
          new URL('assets/stage/medal.glb', location.href).href).length)).toBe(0)
      }
      await page.locator('.riddle-next').tap()
    }
    await expect(page.locator('.focus-view')).toBeHidden()
    await expect(page.locator('.spy')).toBeFocused()
    await expect(page).toHaveURL(/#corsa$/)
    await expect(page.locator('body')).toHaveAttribute('data-section', 'corsa')
    await expect(page.locator('.poster')).toHaveAttribute('src', /corsa\.webp$/)
    await expect(page.locator('.motion')).toHaveAccessibleName('Play animation')
  })
})

test('rotate without answering, miss a clue and retry with words in Italian', async ({ page, browserName }) => {
  await page.setViewportSize({ width: 1024, height: 740 })
  await page.goto(game + '#archivio')
  await page.locator('[data-lang=it]').click()
  await page.locator('#ask-q').fill('Pip?')
  await page.locator('.spy').press('Enter')
  await expect(page.locator('#riddle-title')).toHaveText(clues.archivio.question.it)
  await expect(page.locator('.hint')).toBeVisible()
  await page.mouse.move(512, 410)
  await page.mouse.down()
  await page.mouse.move(649, 379, { steps: 8 })
  await page.mouse.move(512, 410, { steps: 8 })
  await page.mouse.up()
  await expect(page.locator('.riddle-tip')).toContainText('Tocca')
  // Restart at the question after pointer rotation focused the canvas.
  // macOS Safari uses Option-Tab to include buttons in the tab order.
  const tab = browserName === 'webkit' ? 'Alt+Tab' : 'Tab'
  await page.locator('#riddle-title').focus()
  await page.keyboard.press(tab)
  await expect(page.locator('.hint')).toBeFocused()
  await page.keyboard.press(tab)
  await expect(page.locator('.word-mode')).toBeFocused()
  await page.keyboard.press('Enter')
  await page.keyboard.press('Enter')
  await expect(page.locator('.riddle-tip')).toContainText('Guarda ancora')
  await page.keyboard.press(tab)
  await page.keyboard.press(tab)
  await page.keyboard.press('Space')
  await expect(page.locator('.riddle-tip')).toHaveText(clues.archivio.story.it)
  await page.keyboard.press('Enter')
  await expect(page.locator('#riddle-title')).toHaveText(clues.camerino.question.it)
  await page.keyboard.press('Escape')
  await expect(page.locator('.spy')).toBeFocused()
  await expect(page.locator('#ask-q')).toHaveValue('Pip?')
  await expect(page).toHaveURL(/#archivio$/)
  await page.locator('.expand').click()
  await expect(page.locator('.focus-view')).toHaveAccessibleName(SECTIONS.at(-1).label.it)
  await expect(page.locator('.riddle')).toBeHidden()
  await expect(page.locator('.spy-marker')).toBeHidden()
})

test('a later model can fail without blocking the round or the return trip', async ({ page }) => {
  await page.route('**/vigilia.glb', route => route.abort())
  await page.goto(game)
  await page.locator('.spy').click()
  await page.locator('.word-mode').click()
  await page.getByRole('button', { name: 'Owl', exact: true }).click()
  await page.locator('.riddle-next').click()
  await expect(page.locator('.riddle-tip')).toContainText('didn’t load')
  await expect(page.locator('.hint')).toBeHidden()
  await page.getByRole('button', { name: 'Bonfire', exact: true }).click()
  await expect(page.locator('.riddle-tip')).toHaveText(clues.vigilia.story.en)
  await page.keyboard.press('Escape')
  await expect(page.locator('.spy')).toBeVisible()
  await expect(page.locator('.poster')).toHaveAttribute('src', /camerino\.webp$/)
})
