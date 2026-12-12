import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'

const cues = JSON.parse(readFileSync(new URL('../public/game/assets/stage/foley.json', import.meta.url)))

test.beforeEach(async ({ page, browserName }) => {
  await page.route('**/api/**', route => route.abort())
  await page.addInitScript(silent => {
    window.AudioContext = class extends AudioContext {
      constructor() {
        super(silent ? { sinkId: { type: 'none' } } : {})
        window.ctx = this
      }
    }
    const connect = AudioNode.prototype.connect
    AudioNode.prototype.connect = function (node) {
      if (node instanceof AudioDestinationNode) window.output = this.gain
      return connect.apply(this, arguments)
    }
    const target = AudioParam.prototype.setTargetAtTime
    AudioParam.prototype.setTargetAtTime = function (value) {
      if (this === window.output) window.volume = value
      return target.apply(this, arguments)
    }
    const start = AudioBufferSourceNode.prototype.start
    window.notes = []
    AudioBufferSourceNode.prototype.start = function (when, offset, duration) {
      window.notes.push({ offset, duration, loop: this.loop, start: this.loopStart, end: this.loopEnd })
      return start.apply(this, arguments)
    }
  }, browserName === 'chromium')
})

test('the sound switch loads once, keeps time and gives the film its own soundtrack', async ({ page, browserName }) => {
  const requests = []
  page.on('request', request => {
    if (request.url().includes('/foley.')) requests.push(request.url().split('/').pop())
  })
  const state = () => page.evaluate(() => window.ctx?.state)
  await page.goto('/game/index.html#vigilia')
  const sound = page.locator('.sound')
  await expect(sound).toBeVisible()
  expect(await state()).toBeUndefined()
  expect(requests.filter(name => !name.endsWith('.js'))).toEqual([])
  await sound.click()
  await expect(sound).toHaveAttribute('aria-busy', 'false')
  await expect(sound).toHaveAttribute('aria-pressed', 'true')
  await expect.poll(state).toBe('running')
  const loops = await page.evaluate(() => window.notes.filter(n => n.loop))
  expect(loops).toHaveLength(3)
  for (const [i, id] of ['air', 'fire', 'water'].entries()) {
    const [offset, duration] = cues[id]
    expect(loops[i].start).toBeCloseTo(offset, 3)
    expect(loops[i].end - loops[i].start).toBeCloseTo(duration, 3)
  }
  const drumHits = () => page.evaluate(at => window.notes.filter(n => n.offset === at).length, cues.drum[0])
  await expect.poll(drumHits).toBeGreaterThan(1)
  await page.locator('.motion').click()
  const held = await drumHits()
  await page.waitForTimeout(620)
  expect(await drumHits()).toEqual(held)
  await page.locator('.film-open').click()
  await expect.poll(() => page.evaluate(() => window.volume)).toBe(0)
  if (browserName === 'chromium') await expect.poll(() => page.evaluate(() => window.output.value)).toBeLessThan(.001)
  await page.locator('.cinema .return').click()
  await expect.poll(() => page.evaluate(() => window.volume)).toBe(1)
  if (browserName === 'chromium') await expect.poll(() => page.evaluate(() => window.output.value)).toBeGreaterThan(.99)
  await expect.poll(state).toBe('running')
  await page.locator('.explore-top').click()
  await page.locator('[data-avatar="1"]').click()
  const walkSound = page.locator('.xp-sound')
  await expect(walkSound).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('.xp .veil.on')).toHaveCount(0)
  await page.keyboard.down('ArrowUp')
  await expect.poll(() => page.evaluate(at => window.notes.filter(n => at.includes(n.offset)).length,
    [cues.step0[0], cues.step1[0]])).toBeGreaterThan(1)
  await page.keyboard.up('ArrowUp')
  await walkSound.click()
  await expect.poll(state).toBe('closed')
  await expect(sound).toHaveAttribute('aria-pressed', 'false')
  expect(requests.filter(name => !name.endsWith('.js')).sort()).toEqual(['foley.json', 'foley.mp3'])
})

test('an interrupted sound download never starts later and a failed download can be retried', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/game/index.html')
  const sound = page.locator('.sound')
  let release
  const held = new Promise(resolve => { release = resolve })
  await page.route('**/foley.mp3', async route => {
    await held
    await route.abort()
  })
  const started = page.waitForRequest('**/foley.mp3')
  await sound.click()
  await started
  await sound.click()
  release()
  await expect(sound).toHaveAttribute('aria-pressed', 'false')
  await sound.click()
  await expect(sound).toHaveAttribute('aria-label', /unavailable/)
  await expect(sound).toHaveAttribute('aria-busy', 'false')
  expect(await page.evaluate(() => window.notes.length)).toBe(0)
  await page.unroute('**/foley.mp3')
  await sound.click()
  await expect.poll(() => page.evaluate(() => window.notes.length)).toBe(3)
  await page.locator('[data-lang=it]').click()
  await expect(sound).toHaveAttribute('aria-label', 'Disattiva suoni')
  await sound.click()
})
