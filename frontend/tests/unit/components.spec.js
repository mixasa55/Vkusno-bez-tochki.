import { mount, flushPromises } from '@vue/test-utils'
import { expect, test, vi, beforeEach } from 'vitest'
import AsyncBoundary from '../../src/components/AsyncBoundary.vue'
import NutritionStrip from '../../src/components/NutritionStrip.vue'
import SearchView from '../../src/views/SearchView.vue'
import { api } from '../../src/api/client'
vi.mock('../../src/api/client', () => ({ api: vi.fn() }))

const boundary = (props) => mount(AsyncBoundary, { props, slots: { default: 'Блюда' } })
test('загрузка скрывает содержимое', () => {
    expect(boundary({ loading: true }).text()).toBe('Загружаем…')
})
test('доступное сообщение об ошибке', () => {
    expect(
        boundary({ error: new Error('Сеть') })
            .get('[role=alert]')
            .text(),
    ).toBe('Сеть')
})
test('повтор после временного отказа', async () => {
    const view = boundary({ error: Object.assign(new Error('Сеть'), { retryable: true }) })
    await view.get('button').trigger('click')
    expect(view.emitted('retry')).toHaveLength(1)
})
test('действие пустого состояния', async () => {
    const view = boundary({ empty: true })
    expect(view.text()).toContain('Ничего не найдено')
    await view.get('button').trigger('click')
    expect(view.emitted('reset')).toHaveLength(1)
})
test('успех', () => expect(boundary({}).text()).toBe('Блюда'))
test('нет данных КБЖУ', () => expect(mount(NutritionStrip).text()).toContain('временно недоступно'))
test('единицы и округление', () => {
    const view = mount(NutritionStrip, {
        props: { value: { kcal: 500, protein_g: 30.09, fat_g: 5, carbs_g: 0 } },
    })
    expect(view.findAll('dd').map((x) => x.text())).toEqual(['500', '30,1 г', '5 г', '0 г'])
})
beforeEach(() => {
    history.replaceState({ search: { text: 'курица, рис' } }, '', '/')
    api.mockReset().mockResolvedValue({ items: [], total: 0 })
})
async function search() {
    const view = mount(SearchView, {
        global: { stubs: { RouterLink: { template: '<div><slot/></div>' } } },
    })
    await flushPromises()
    return view
}
test.each(['!!!', '', 'рис,рис', 'рис, масло, яйца, сыр', 'а'.repeat(41)])(
    'неверный ввод %s',
    async (name) => {
        const view = await search()
        await view.get('input').setValue(name)
        await view.get('form').trigger('submit')
        expect(view.get('[role=alert]').text()).toEqual(view.get('input').attributes('placeholder'))
        expect(api).toHaveBeenCalledOnce()
    },
)
test('один продукт вызывает подсказку', async () => {
    api.mockResolvedValue({ items: [], warning: 'Введите 2–3 продукта для точного поиска' })
    expect((await search()).text()).toContain('точного поиска')
})
test('снятие выбора', async () => {
    const view = await search()
    await view.get('button[aria-pressed=true]').trigger('click')
    expect(view.get('input').element.value).toBe('рис')
})
test('отправка фильтра', async () => {
    const view = await search()
    const modal = HTMLDialogElement.prototype
    modal.showModal = vi.fn()
    modal.close = vi.fn()
    modal.getAnimations = () => []
    await view.get('.filter').trigger('click')
    await view.get('[aria-label="Калории до, ккал"]').setValue(500)
    await view.get('dialog form').trigger('submit')
    await flushPromises()
    expect(api.mock.lastCall[2].body.max_kcal).toBe(500)
})
test('показывает новый вид рецепта', async () => {
    api.mockResolvedValue({
        items: [{ id: 'one', title: 'Новый', kind: 'future', missing_ingredients: [] }],
        total: 1,
    })
    expect((await search()).text()).toContain('Новый')
})
test('сбой и повторный поиск', async () => {
    api.mockRejectedValueOnce(Object.assign(new Error('Ошибка'), { retryable: true }))
    const view = await search()
    await view.get('[role=alert] button').trigger('click')
    await flushPromises()
    expect(view.text()).toContain('Ничего не найдено')
})

test('главная не заполняет продукты за пользователя', async () => {
    history.replaceState({}, '', '/')
    api.mockRejectedValue({ status: 404 }).mockResolvedValueOnce({ id: 'a', title: 'Омлет' })
    const view = await search()
    expect(view.get('input').element.value).toBe('')
    expect(view.findAll('.card')).toHaveLength(1)
    expect(view.text()).toContain('Омлет')
})
