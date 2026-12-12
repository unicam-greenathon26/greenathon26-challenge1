import { test, expect } from '@playwright/test'

test('the town is silent on arrival and releases its audio when out of view', async ({ page, browserName }) => {
  const requests = []
  page.on('request', request => {
    if (request.url().endsWith('.mp3')) requests.push(request.url().split('/').pop())
  })
  // Observe real playback, including the browser's own MP3 decoder and loop point.
  await page.addInitScript(silentSink => {
    // Let the audio clock advance on a Mac with no active output device.
    if (silentSink) {
      window.AudioContext = class extends AudioContext {
        constructor() { super({ sinkId: { type: 'none' } }) }
      }
    }
    const stop = AudioBufferSourceNode.prototype.stop
    AudioBufferSourceNode.prototype.stop = function (time) {
      this.fade = time - this.context.currentTime
      window.fades.push(this.fade)
      return stop.call(this, time)
    }
    const start = AudioBufferSourceNode.prototype.start
    window.voices = []
    window.fades = []
    AudioBufferSourceNode.prototype.start = function (...args) {
      this.addEventListener('ended', () => window.voices.splice(window.voices.indexOf(this), 1))
      window.voices.push(this)
      return start.apply(this, args)
    }
  }, browserName === 'chromium')
  const voices = () => page.evaluate(() => window.voices.filter(v => !v.fade).map(v => ({
    duration: Math.round(v.buffer.duration),
    loop: v.loop,
  })))
  const singleLoop = [{ duration: 30, loop: true }]
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  const sound = page.locator('.sound')
  await page.getByRole('button', { name: 'Morning', exact: true }).click()
  await expect(sound).toHaveAttribute('aria-pressed', 'false')
  expect(requests).toEqual([])
  await sound.click()
  await expect.poll(voices).toEqual(singleLoop)
  await page.getByRole('button', { name: 'Night', exact: true }).click()
  await expect.poll(() => requests).toEqual(['day.mp3', 'night.mp3'])
  await expect.poll(() => page.evaluate(() => window.voices.length)).toBe(2)
  expect(await page.evaluate(() => window.voices[0].fade)).toBeCloseTo(1.15, 1)
  await expect.poll(voices).toEqual(singleLoop)
  // WebKit can decode and schedule, but needs a speaker to tick in real time.
  if (browserName === 'chromium') {
    await expect.poll(() => page.evaluate(() => window.voices.length)).toBe(1)
  }
  await page.evaluate(() => scrollTo(0, document.body.scrollHeight))
  await expect.poll(voices).toEqual([])
  await page.evaluate(() => scrollTo(0, 0))
  await expect.poll(voices).toEqual(singleLoop)
  await page.getByRole('button', { name: 'Morning', exact: true }).click()
  await expect.poll(() => page.evaluate(() => window.fades.at(-1))).toBeCloseTo(1.15, 1)
  await sound.click()
  await expect.poll(voices).toEqual([])
  for (const fade of await page.evaluate(() => window.fades.slice(-2))) {
    expect(fade).toBeCloseTo(.18, 1)
  }
  expect(requests).toEqual(['day.mp3', 'night.mp3'])
})

test('an audio error leaves a retryable control', async ({ page }) => {
  await page.route('**/*.mp3', route => route.abort())
  await page.goto('/')
  await page.locator('.sound').click()
  await expect(page.getByText('Sound is unavailable.', { exact: false })).toBeVisible()
  await expect(page.locator('.sound')).toHaveAttribute('aria-pressed', 'false')
  await expect(page.locator('.sound')).toHaveAttribute('aria-busy', 'false')
})

test('a sound tap during a slow picture change waits for the selected landscape', async ({ page }) => {
  const music = []
  page.on('request', request => {
    if (request.url().endsWith('.mp3')) music.push(request.url().split('/').pop())
  })
  let release
  const gate = new Promise(resolve => { release = resolve })
  await page.route('**/panorama/day.webp', async route => {
    await gate
    await route.continue()
  })
  await page.goto('/')
  const sound = page.locator('.sound')
  const day = page.getByRole('button', { name: 'Morning', exact: true })
  await day.click()
  await expect(day).toHaveAttribute('aria-busy','true')
  await sound.click()
  await expect(sound).toHaveAttribute('aria-busy','true')
  await expect(page.locator('.landscape img.lit')).toHaveAttribute('src','/panorama/sunset.webp')
  expect(music).toEqual([])
  release()
  await expect(day).toHaveAttribute('aria-pressed','true')
  await expect(sound).toHaveAttribute('aria-busy','false')
  await expect(sound).toHaveAttribute('aria-pressed','true')
  expect(music).toEqual(['day.mp3'])
})

test('muting before a pending landscape arrives cancels its sound', async ({ page }) => {
  let release
  const gate = new Promise(resolve => { release = resolve })
  const music = []
  await page.route('**/*.mp3', route => {
    music.push(route.request().url())
    return route.abort()
  })
  await page.route('**/panorama/night.webp', async route => {
    await gate
    await route.continue()
  })
  await page.goto('/')
  const night = page.getByRole('button', { name: 'Night', exact: true })
  await night.click()
  await page.locator('.sound').click()
  await expect(page.locator('.sound')).toHaveAttribute('aria-busy','true')
  await page.locator('.sound').click()
  release()
  await expect(night).toHaveAttribute('aria-pressed','true')
  await expect(page.locator('.sound')).toHaveAttribute('aria-busy','false')
  expect(music).toEqual([])
})
