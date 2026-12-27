import { defineConfig } from '@playwright/test'
export default defineConfig({
    testDir: './tests/e2e',
    workers: 1,
    timeout: 25000,
    use: {
        baseURL: process.env.WEB_URL || 'http://127.0.0.1:3001',
        locale: 'ru-RU',
        viewport: { width: 1366, height: 960 },
        screenshot: 'only-on-failure',
        trace: 'off',
    },
    projects: [
        { name: 'e2e', testMatch: /journey.spec.js/ },
        { name: 'a11y', testMatch: /access.spec.js/ },
    ],
    reporter: [['list'], ['html', { open: 'never' }]],
})
