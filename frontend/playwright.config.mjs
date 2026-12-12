import { defineConfig } from '@playwright/test'

const url = process.env.CAMERINO_TEST_URL
export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.spec.mjs',
  workers: 2,
  use: {
    baseURL: url ?? 'http://127.0.0.1:5187',
    trace: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: {
        browserName: 'chromium',
        // Use full Chromium so WebGL and frame timing match the interactive app.
        channel: process.env.CAMERINO_CHROME_CHANNEL ?? 'chromium',
        launchOptions: { args: ['--enable-unsafe-swiftshader'] },
      },
    },
    { name: 'webkit', use: { browserName: 'webkit' } },
  ],
  webServer: url ? undefined : {
    command: 'npm run build && npm run preview -- --host 127.0.0.1 --port 5187 --strictPort',
    url: 'http://127.0.0.1:5187',
  },
})
