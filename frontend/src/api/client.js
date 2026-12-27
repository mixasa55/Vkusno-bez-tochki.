import { ref } from 'vue'
import { validate } from './validate'

export const signedIn = ref(false)
let access = '',
    refreshing = null,
    revision = 0
const messages = {
    400: 'Проверьте введённые данные.',
    401: 'Проверьте логин и пароль или войдите снова.',
    403: 'Только автор может создать рецепт.',
    404: 'Рецепт не найден.',
    409: 'Запись уже существует.',
    422: 'Проверьте поля формы.',
    429: 'Слишком много попыток. Попробуйте через минуту.',
    500: 'Ошибка сервера. Попробуйте ещё раз.',
    502: 'Сервис временно недоступен.',
    503: 'Сервис временно недоступен.',
    504: 'Сервис не успел ответить.',
}
export class ApiError extends Error {
    constructor(status, problem) {
        const type = problem?.type?.split(':').at(-1)
        super(
            (messages[type] || messages[status] || 'Не удалось выполнить запрос.') +
                (problem?.request_id ? ' Код обращения ' + problem.request_id : ''),
        )
        this.status = status
        this.retryable = status >= 500
        this.fields = problem?.fields || []
    }
}
function remember(value) {
    access = value
    signedIn.value = Boolean(access)
}
export async function login(form) {
    const pair = await api('/auth/login', 'Tokens', { body: form })
    revision++
    remember(pair.access_token)
}
export async function logout() {
    revision++
    remember('')
    await api('/auth/logout', null, { method: 'POST' })
}
export async function refresh() {
    if (!refreshing) {
        const current = revision
        refreshing = api('/auth/refresh', 'Tokens', { method: 'POST' })
            .then((pair) => {
                if (current !== revision) throw new ApiError(401)
                remember(pair.access_token)
            })
            .catch((err) => {
                if (err.status === 401 && current === revision) remember('')
                throw err
            })
            .finally(() => {
                refreshing = null
            })
    }
    return refreshing
}
export async function api(path, schema, options = {}, retried = false) {
    const { body, key, auth = false, method = body ? 'POST' : 'GET' } = options
    const headers = {}
    if (body) headers['Content-Type'] = 'application/json'
    if (key) headers['Idempotency-Key'] = key
    const sent = access,
        version = revision
    if (auth && sent) headers.Authorization = 'Bearer ' + sent
    let response, text
    try {
        response = await fetch('/api/v1' + path, {
            method,
            headers,
            credentials: 'same-origin',
            body: body ? JSON.stringify(body) : undefined,
            signal: AbortSignal.timeout(8000),
        })
        text = await response.text()
    } catch (err) {
        throw Object.assign(
            new Error(
                err.name === 'TimeoutError'
                    ? 'Время ожидания истекло.'
                    : 'Нет связи с сервером. Проверьте подключение.',
            ),
            { retryable: true },
        )
    }
    if (response.status === 401 && auth && !retried && version === revision) {
        if (access === sent) await refresh()
        return api(path, schema, options, true)
    }
    let data = null
    try {
        data = JSON.parse(text)
    } catch {
        /* An intermediary may return plain text. */
    }
    if (!response.ok) {
        if (response.headers.get('content-type')?.includes('application/problem+json'))
            validate('Problem', data)
        throw new ApiError(response.status, data)
    }
    return schema ? validate(schema, data) : null
}
