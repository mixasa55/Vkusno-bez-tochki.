import { test, vi, expect, afterEach } from 'vitest'
import { api, login, logout, signedIn } from '../../src/api/client'
afterEach(() => vi.unstubAllGlobals())
const result = (status, body) => new Response(body ? JSON.stringify(body) : null, { status })
test('одна ротация на два истёкших запроса, затем выход', async () => {
    let count = 0
    vi.stubGlobal(
        'fetch',
        vi.fn(async (path, options) => {
            if (path.endsWith('/login')) return result(200, { access_token: 'first' })
            if (path.endsWith('/refresh')) {
                count++
                return result(200, { access_token: 'next' })
            }
            if (path.endsWith('/logout')) return result(204)
            return options.headers.Authorization === 'Bearer next'
                ? result(200, { status: 'ok' })
                : result(401)
        }),
    )
    await login({})
    await Promise.all([1, 2].map(() => api('/health', 'HealthResponse', { auth: true })))
    expect(count).toBe(1)
    await logout()
    expect(signedIn.value).toBe(false)
})
test('повторный 401 не запускает цикл', async () => {
    const send = vi.fn(async (path) =>
        path.endsWith('/refresh') ? result(200, { access_token: 'third' }) : result(401),
    )
    vi.stubGlobal('fetch', send)
    await expect(api('/recipes', null, { auth: true })).rejects.toMatchObject({ status: 401 })
    expect(send).toHaveBeenCalledTimes(3)
})
test('обрыв связи не вызывает выход и не удаляет cookie', async () => {
    const send = vi.fn().mockResolvedValueOnce(result(401)).mockRejectedValueOnce(new TypeError())
    vi.stubGlobal('fetch', send)
    await expect(api('/recipes', null, { auth: true })).rejects.toMatchObject({ retryable: true })
    expect(send).toHaveBeenCalledTimes(2)
    expect(send.mock.lastCall[0]).toMatch(/refresh$/)
})
test.each([502, 504])('Ответ прокси %i', async (status) => {
    vi.stubGlobal('fetch', async () => new Response('unavailable', { status }))
    await expect(api('/recipes')).rejects.toMatchObject({ status, retryable: true })
})
test('предел ожидания', async () => {
    vi.stubGlobal('fetch', async () => {
        throw new DOMException('timeout', 'TimeoutError')
    })
    await expect(api('/recipes')).rejects.toThrow('Время ожидания')
})
