import { test, expect } from '@playwright/test'
async function shot(page, name) {
    await page.evaluate(() => document.fonts.ready)
    await page.screenshot({
        path: 'test-results/' + name + '.png',
        fullPage: true,
        animations: 'disabled',
    })
}
test('поиск с клавиатуры, фильтры, КБЖУ, цены и шаги', async ({ page }) => {
    await page.goto('/')
    const field = page.getByRole('textbox', { name: 'Ингредиенты через запятую' })
    const card = page.getByRole('link', { name: /Курица с рисом и томатами/ })
    await expect(card).toBeVisible()
    await shot(page, 'search')
    await page.setViewportSize({ width: 390, height: 844 })
    await shot(page, 'mobile')
    await page.setViewportSize({ width: 1366, height: 960 })
    await field.fill('курица, рис')
    await field.press('Enter')
    await expect(page.locator('.card')).toHaveCount(2)
    await shot(page, 'pair')
    await page.getByRole('button', { name: 'КБЖУ' }).click()
    await page.getByLabel('Калории от, ккал').fill('300')
    await page.getByLabel('Калории до, ккал').fill('500')
    await page.getByLabel('Белок до, г').fill('50')
    await page.getByLabel('Белок от, г').fill('30')
    await shot(page, 'limits')
    await page.getByRole('button', { name: 'Применить' }).click()
    await expect(card).toBeVisible()
    await expect(card).toContainText('341,5')
    await shot(page, 'filters')
    await card.focus()
    await expect(card).toBeFocused()
    await card.press('Enter')
    await expect(page.getByText('Как приготовить')).toBeVisible()
    await expect(page.getByText('119 ₽')).toBeVisible()
    await shot(page, 'detail')
    await page.setViewportSize({ width: 390, height: 844 })
    await shot(page, 'phone-detail')
    await page.goBack()
    await expect(card).toBeVisible()
    await shot(page, 'phone')
    await page.getByRole('button', { name: 'КБЖУ' }).click()
    await expect(page.getByLabel('Калории от, ккал')).toHaveValue('300')
    await expect(page.getByLabel('Белок до, г')).toHaveValue('50')
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
})
test('вход, двойное нажатие, потерянный ответ, повтор и выход', async ({ page }) => {
    const keys = []
    await page.goto('/')
    await page.getByRole('link', { name: 'Мой рецепт' }).click()
    await page.getByLabel('Логин').fill(process.env.DEMO_LOGIN || 'demo')
    await page.getByLabel('Пароль').fill(process.env.DEMO_PASSWORD)
    await page.getByRole('button', { name: 'Войти' }).click()
    await page.getByLabel('Название').fill('Домашнее филе')
    await page
        .getByLabel('Шаги приготовления')
        .fill('Нарежьте филе.\nПотушите под крышкой до готовности.')
    await shot(page, 'draft')
    let id
    await page.route('**/api/v1/recipes', async (route) => {
        keys.push(route.request().headers()['idempotency-key'])
        const response = await route.fetch()
        const data = await response.json()
        if (keys.length === 1) {
            id = data.id
            await route.fulfill({ status: 504, body: 'timeout' })
        } else {
            expect(data.id).toBe(id)
            await route.fulfill({ response })
        }
    })
    await page.getByRole('button', { name: 'Сохранить черновик' }).dblclick()
    await expect(page.getByRole('alert')).toBeVisible()
    expect(keys.length).toBe(1)
    await page.getByRole('button', { name: 'Повторить' }).click()
    await expect(page.getByRole('heading', { name: 'Черновик сохранён' })).toBeVisible()
    expect(keys).toHaveLength(2)
    expect(keys[0]).toBeTruthy()
    expect(keys[0]).toBe(keys[1])
    await shot(page, 'saved')
    await page.getByRole('link', { name: 'Открыть рецепт' }).click()
    await expect(page.getByRole('heading', { name: 'Домашнее филе' })).toBeVisible()
    await page.reload()
    await expect(page.getByRole('heading', { name: 'Домашнее филе' })).toBeVisible()
    await page.getByRole('button', { name: 'Выйти' }).click()
    await expect(page.getByRole('heading', { name: 'Что приготовить?' })).toBeVisible()
})
test('пустой результат, потеря цен и сбой прокси', async ({ page }) => {
    await page.goto('/')
    const field = page.getByLabel('Ингредиенты через запятую')
    const card = page.getByRole('link', { name: /Курица с рисом и томатами/ })
    await expect(card).toBeVisible()
    await field.fill('рис, сыр')
    await field.press('Enter')
    await expect(page.getByText('Ничего не найдено')).toBeVisible()
    await shot(page, 'empty')
    await page.getByRole('button', { name: 'Попробовать курицу с рисом' }).click()
    await page.route('**/api/v1/prices?*', (route) =>
        route.fulfill({ json: { items: [], snapshot_collected_at: null } }),
    )
    await card.click()
    await expect(page.getByText('Цены временно недоступны')).toBeVisible()
    await expect(page.getByText('Как приготовить')).toBeVisible()
    await shot(page, 'unavailable')
    await page.route('**/api/v1/recipes/search', (route) =>
        route.fulfill({ status: 502, body: 'bad gateway' }),
    )
    await page.getByText('К поиску').click()
    await expect(page.getByRole('alert')).toContainText('Сервис временно недоступен')
    await shot(page, 'error')
})

test('деморежим хранит один пример только во вкладке', async ({ page }) => {
    const writes = []
    page.on('request', (req) => {
        if (req.method() === 'POST' && /\/recipes$/.test(req.url())) writes.push(req.url())
    })
    await page.goto('/')
    const open = async () => {
        await page.getByRole('link', { name: 'Мой рецепт' }).click()
        await page.getByRole('button', { name: 'Попробовать без входа' }).click()
    }
    await open()
    const title = page.getByLabel('Название')
    await title.fill('Пробный омлет')
    await page.getByRole('button', { name: 'Сохранить в этой вкладке' }).click()
    await expect(page.getByRole('button', { name: 'Сохранено в этой вкладке' })).toBeVisible()
    await expect(title).toBeVisible()
    await expect(page.getByRole('alert')).toHaveCount(0)
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).not.toBeVisible()
    await page.reload()
    await open()
    await expect(title).toHaveValue('Пробный омлет')
    expect(writes).toEqual([])
})

test('магазины рядом — координаты, пустой район, отказ и таймаут', async ({ page, context }) => {
    await context.grantPermissions(['geolocation'])
    await context.setGeolocation({ latitude: 54.99, longitude: 73.36 })
    await page.goto('/')
    await page.locator('.card').first().click()
    const find = page.getByRole('button', { name: 'Магазины рядом' })
    await page.route('**/api/v1/prices?*lat=*', (route) =>
        route.fulfill({ json: { items: [], snapshot_collected_at: null } }),
    )
    const request = page.waitForRequest(
        (req) => req.url().includes('lat=54.99') && req.url().includes('lon=73.36'),
    )
    await find.click()
    await request
    await expect(page.getByText('В радиусе 2 км нет цен на эти продукты')).toBeVisible()
    await page.getByRole('button', { name: 'Все магазины' }).click()
    for (const [code, message] of [
        [1, 'Доступ к геолокации закрыт'],
        [2, 'Браузер не смог определить координаты'],
        [3, 'За 15 секунд координаты не получены'],
    ]) {
        await page.evaluate((code) => {
            navigator.geolocation.getCurrentPosition = (_, fail) => fail({ code })
        }, code)
        await find.click()
        await expect(page.getByText(message, { exact: false })).toBeVisible()
    }
})
