<script setup>
import { ref, reactive, watch, computed, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDialog } from '../components/useDialog'
import { Plus, X } from 'lucide-vue-next'
import { api, login, signedIn } from '../api/client'
const route = useRoute(),
    router = useRouter()
const { dialog, closing, dismiss } = useDialog(() => {
    if (history.state?.back) router.back()
    else router.replace('/')
})
const credentials = reactive({ login: '', password: '' })
const draft = reactive({
    title: '',
    kind: 'everyday',
    servings: 2,
    cooking_time_min: 25,
    ingredients: [{ ingredient_id: 'ing-chicken', amount_g: 200 }],
})
const products = {
    'ing-chicken': 'Курица',
    'ing-rice': 'Рис',
    'ing-tomato': 'Помидоры',
    'ing-egg': 'Яйца',
    'ing-oil': 'Масло',
    'ing-cheese': 'Сыр',
}
const instructions = ref(''),
    busy = ref(false),
    err = ref(null),
    created = ref(null),
    issue = ref('')
const demo = ref(false)
const savedHere = ref(false)
const stage = computed(() => (created.value ? 'saved' : demo.value ? 'example' : route.path))
watch(stage, async () => {
    const el = dialog.value
    if (!el) return
    const before = el.offsetHeight
    await nextTick()
    if (!dialog.value) return
    el.scrollTop = 0
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const after = el.offsetHeight
    const duration = 260
    el.animate(
        [
            { height: before + 'px', overflow: 'hidden' },
            { height: after + 'px', overflow: 'hidden' },
        ],
        { duration, easing: 'cubic-bezier(.2,.7,.25,1)' },
    )
    el.querySelector('.author-stage').animate([{ opacity: 0 }, { opacity: 1 }], {
        duration,
        easing: 'ease-in-out',
    })
})
const demoKey = 'vkusno-demo-draft'
async function tryDemo() {
    credentials.password = ''
    err.value = null
    demo.value = true
    draft.title = 'Омлет с сыром'
    draft.cooking_time_min = 12
    draft.ingredients = [
        { ingredient_id: 'ing-egg', amount_g: 200 },
        { ingredient_id: 'ing-cheese', amount_g: 60 },
    ]
    instructions.value = 'Взбейте яйца с тёртым сыром.\nЖарьте под крышкой 5 минут.'
    try {
        const saved = JSON.parse(sessionStorage.getItem(demoKey))
        if (saved) {
            Object.assign(draft, saved.recipe)
            instructions.value = saved.instructions
        }
    } catch {
        /* Пример доступен и без хранилища. */
    }
    await nextTick()
    dialog.value?.querySelector('input')?.focus({ preventScroll: true })
}
let previous = '',
    key = ''
watch(
    () => route.path,
    () => {
        err.value = null
        issue.value = ''
        dialog.value?.scrollTo(0, 0)
    },
)
function removeProduct(n) {
    savedHere.value = false
    draft.ingredients.splice(n, 1)
}
function add() {
    savedHere.value = false
    const id = Object.keys(products).find((k) => !draft.ingredients.some((i) => i.ingredient_id === k))
    if (id) draft.ingredients.push({ ingredient_id: id, amount_g: 100 })
}
async function submit() {
    if (busy.value || created.value) return
    busy.value = true
    err.value = null
    issue.value = ''
    try {
        if (!demo.value && route.path === '/login') {
            await login({ ...credentials })
            credentials.password = ''
            if (dialog.value) await router.replace('/draft')
            return
        }
        if (!draft.title.trim()) {
            issue.value = 'Введите название рецепта.'
            return
        }
        if (new Set(draft.ingredients.map((i) => i.ingredient_id)).size !== draft.ingredients.length) {
            issue.value = 'Укажите каждый продукт один раз.'
            return
        }
        if (demo.value) {
            try {
                sessionStorage.setItem(
                    demoKey,
                    JSON.stringify({ recipe: draft, instructions: instructions.value }),
                )
                savedHere.value = true
            } catch {
                issue.value = 'Браузер запретил сохранение в этой вкладке.'
            }
            return
        }
        const body = {
            ...draft,
            steps: instructions.value
                .split('\n')
                .map((s) => s.trim())
                .filter(Boolean)
                .map((instruction, i) => ({ position: i + 1, instruction })),
        }
        const fingerprint = JSON.stringify(body)
        if (previous !== fingerprint) {
            key = crypto.randomUUID()
            previous = fingerprint
        }
        created.value = await api('/recipes', 'RecipeResponse', { body, key, auth: true })
    } catch (e) {
        err.value = e
    } finally {
        busy.value = false
        await nextTick()
        if (created.value) dialog.value?.querySelector('.primary')?.focus()
        else if (!demo.value && !err.value && !issue.value) dialog.value?.querySelector('input')?.focus()
    }
}
</script>
<template>
    <dialog
        ref="dialog"
        class="modal author"
        :class="{ closing }"
        aria-labelledby="author-title"
        @cancel.prevent="!busy && dismiss()"
        @click.self="!busy && dismiss()"
    >
        <div class="modal-body">
            <div class="modal-head">
                <div><img src="/mark.svg" width="32" height="30" alt="" />Мой рецепт</div>
                <button
                    type="button"
                    class="dismiss"
                    aria-label="Закрыть"
                    :disabled="busy"
                    @click="dismiss"
                >
                    <X :size="20" />
                </button>
            </div>
            <div class="author-stage" :key="stage">
                <div v-if="created" role="status">
                    <h1 id="author-title">Черновик сохранён</h1>
                    <p>Этот рецепт видите только вы.</p>
                    <RouterLink replace class="primary" :to="'/recipe/' + created.id + '?draft=1'"
                        >Открыть рецепт</RouterLink
                    >
                </div>
                <form v-else @submit.prevent="submit" @input="savedHere = false">
                    <fieldset :disabled="busy">
                        <template v-if="!demo && route.path === '/login'">
                            <h1 id="author-title">Вход для автора</h1>
                            <p>Войдите, чтобы сохранить личный рецепт. Искать блюда можно без входа.</p>
                            <label
                                >Логин<input
                                    autofocus
                                    v-model.trim="credentials.login"
                                    autocomplete="username"
                                    required
                                    maxlength="64"
                            /></label>
                            <label
                                >Пароль<input
                                    v-model="credentials.password"
                                    type="password"
                                    autocomplete="current-password"
                                    required
                                    maxlength="128"
                            /></label>
                        </template>
                        <template v-else>
                            <h1 id="author-title">{{ demo ? 'Пример рецепта' : 'Новый черновик' }}</h1>
                            <p v-if="demo" class="small">
                                Деморежим · пример хранится до закрытия вкладки.
                            </p>
                            <label
                                >Название<input
                                    autofocus
                                    v-model="draft.title"
                                    required
                                    maxlength="200"
                                    placeholder="Например, домашний омлет"
                            /></label>
                            <p v-if="issue" role="alert" class="error">{{ issue }}</p>
                            <div class="fields">
                                <label
                                    >Порции<input
                                        v-model.number="draft.servings"
                                        type="number"
                                        min="1"
                                        max="10000"
                                        required
                                /></label>
                                <label
                                    >Минуты<input
                                        v-model.number="draft.cooking_time_min"
                                        type="number"
                                        min="1"
                                        max="120"
                                        required
                                /></label>
                            </div>
                            <h2>Продукты на всё блюдо</h2>
                            <div v-for="(row, n) in draft.ingredients" :key="n" class="fields">
                                <label
                                    >Продукт {{ n + 1
                                    }}<select v-model="row.ingredient_id">
                                        <option v-for="(name, id) in products" :key="id" :value="id">
                                            {{ name }}
                                        </option>
                                    </select></label
                                >
                                <label
                                    >Граммы<input
                                        v-model.number="row.amount_g"
                                        type="number"
                                        min="0.1"
                                        max="1000000"
                                        step="0.1"
                                        required
                                /></label>
                                <button
                                    v-if="draft.ingredients.length > 1"
                                    type="button"
                                    class="outline"
                                    :aria-label="'Удалить продукт ' + (n + 1)"
                                    @click="removeProduct(n)"
                                >
                                    <X :size="16" />
                                </button>
                            </div>
                            <button
                                v-if="draft.ingredients.length < 6"
                                class="link"
                                type="button"
                                @click="add"
                            >
                                <Plus :size="16" />Добавить продукт
                            </button>
                            <label
                                >Шаги приготовления<textarea
                                    v-model="instructions"
                                    rows="3"
                                    placeholder="Каждый шаг с новой строки"
                                />
                            </label>
                        </template>
                        <p v-if="err" class="error" role="alert">
                            {{ err.message }}
                            <RouterLink v-if="!signedIn && route.path === '/draft'" replace to="/login"
                                >Войти</RouterLink
                            >
                        </p>
                        <button class="primary" :class="{ saved: savedHere }" aria-live="polite">
                            {{
                                busy
                                    ? 'Отправляем…'
                                    : err?.retryable
                                      ? 'Повторить'
                                      : demo
                                        ? savedHere
                                            ? '✓ Сохранено в этой вкладке'
                                            : 'Сохранить в этой вкладке'
                                        : route.path === '/login'
                                          ? 'Войти'
                                          : 'Сохранить черновик'
                            }}
                        </button>
                        <button
                            v-if="!demo && route.path === '/login'"
                            type="button"
                            class="outline demo"
                            @click="tryDemo"
                        >
                            Попробовать без входа
                        </button>
                    </fieldset>
                </form>
            </div>
        </div>
    </dialog>
</template>
