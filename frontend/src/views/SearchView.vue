<script setup>
import { inject, onBeforeUnmount, nextTick, onMounted, ref, reactive, computed } from 'vue'
import {
    Search,
    SlidersHorizontal,
    Clock,
    Flame,
    X,
    Check,
    Plus,
    ShoppingBasket,
    ArrowRight,
} from 'lucide-vue-next'
import NutritionFilters from '../components/NutritionFilters.vue'
import ChoiceBar from '../components/ChoiceBar.vue'
import FoodArt from '../components/FoodArt.vue'
import { photos } from '../menu'
import NutritionStrip from '../components/NutritionStrip.vue'
import AsyncBoundary from '../components/AsyncBoundary.vue'
import { api } from '../api/client'
const emit = defineEmits(['ready'])
const showPhotos = inject('showPhotos', true)
const ingredients = ['курица', 'рис', 'помидоры', 'яйца', 'сыр', 'масло']
const emptyLimits = { minKcal: '', kcal: '', protein: '', maxProtein: '' }
const form = reactive({ text: '', ...emptyLimits, ...history.state?.search })
const results = ref(null),
    loading = ref(false),
    error = ref(null),
    filters = ref(false)
const issue = ref(''),
    submitted = ref([]),
    offset = ref(0)
let issueTimer
function warn(message) {
    clearTimeout(issueTimer)
    issue.value = message
    issueTimer = setTimeout(() => {
        issue.value = ''
    }, 4000)
}
onBeforeUnmount(() => clearTimeout(issueTimer))
const limits = computed(() =>
    [
        form.minKcal && { key: 'minKcal', text: 'от ' + form.minKcal + ' ккал' },
        form.maxProtein && { key: 'maxProtein', text: 'до ' + form.maxProtein + ' г белка' },
        form.kcal && { key: 'kcal', text: 'до ' + form.kcal + ' ккал' },
        form.protein && { key: 'protein', text: 'от ' + form.protein + ' г белка' },
    ].filter(Boolean),
)
const sort = ref(history.state?.recipeSort || 'match')
const dishes = computed(() => {
    const list = results.value?.items || []
    if (results.value?.total > 12 || sort.value === 'match') return list
    return [...list].sort((a, b) =>
        sort.value === 'time'
            ? a.cooking_time_min - b.cooking_time_min
            : (a.nutrition_per_portion?.kcal ?? Infinity) - (b.nutrition_per_portion?.kcal ?? Infinity),
    )
})
function names() {
    return form.text
        .toLowerCase()
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)
}
function toggle(item) {
    const list = names()
    if (list.includes(item)) list.splice(list.indexOf(item), 1)
    else if (list.length < 3) list.push(item)
    else {
        warn('До 3 продуктов')
        return
    }
    issue.value = ''
    form.text = list.join(', ')
}
let catalog
async function featured() {
    loading.value = true
    error.value = null
    submitted.value = []
    try {
        catalog ??= await Promise.all(
            Object.keys(photos).map(async (id) => {
                try {
                    return await api('/recipes/' + id, 'RecipeResponse')
                } catch (e) {
                    if (e.status === 404) return null
                    throw e
                }
            }),
        )
        const items = catalog.filter((item) => {
            if (!item) return false
            const n = item.nutrition_per_portion
            return (
                (!form.minKcal || n?.kcal >= form.minKcal) &&
                (!form.maxProtein || n?.protein_g <= form.maxProtein) &&
                (!form.kcal || n?.kcal <= form.kcal) &&
                (!form.protein || n?.protein_g >= form.protein)
            )
        })
        results.value = { items, total: items.length, suggest_reset_filters: !!limits.value.length }
    } catch (e) {
        error.value = e
    } finally {
        loading.value = false
    }
}
function clear() {
    form.text = issue.value = ''
    Object.assign(form, emptyLimits)
    filters.value = false
    history.replaceState({ ...history.state, search: null }, '')
    featured()
}
async function applyLimits(values) {
    filters.value = false
    if (!values) return
    await nextTick()
    const update = async () => {
        issue.value = ''
        Object.assign(form, values)
        if (form.text.trim()) await search()
        else {
            history.replaceState({ ...history.state, search: { ...form } }, '')
            await featured()
        }
        await nextTick()
    }
    // Снимок сохраняет старую сетку, пока обновляются фильтры и число колонок.
    if (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        document.startViewTransition(() =>
            Promise.race([update(), new Promise((resolve) => setTimeout(resolve, 300))]),
        )
    } else await update()
}
function reset() {
    if (limits.value.length && (!submitted.value.length || results.value?.suggest_reset_filters))
        return applyLimits(emptyLimits)
    Object.assign(form, emptyLimits)
    if (!names().length || !results.value?.suggest_reset_filters) form.text = 'курица, рис'
    search()
}
async function search(page = 0) {
    if (loading.value) return
    const list = names()
    issue.value = ''
    if (!list.length) return warn('Введите продукт')
    if (list.length > 3) return warn('До 3 продуктов')
    if (new Set(list).size !== list.length) return warn('Уберите повтор')
    if (list.some((s) => s.length > 40)) return warn('До 40 букв')
    if (list.some((s) => !/^[а-яёa-z][а-яёa-z -]*$/i.test(s))) return warn('Только буквы')
    loading.value = true
    error.value = null
    submitted.value = list
    offset.value = page
    history.replaceState({ ...history.state, search: { ...form } }, '')
    try {
        results.value = await api('/recipes/search', 'Results', {
            body: {
                ingredients: list,
                min_kcal: form.minKcal || null,
                max_kcal: form.kcal || null,
                max_protein_g: form.maxProtein || null,
                min_protein_g: form.protein || null,
                offset: page,
            },
        })
    } catch (e) {
        error.value = e
    } finally {
        loading.value = false
    }
}
function rememberSort(value) {
    history.replaceState({ ...history.state, recipeSort: value }, '')
}
onMounted(async () => {
    // При возврате из карточки высота каталога известна только после ответа API.
    const top = history.state?.scroll?.top
    await (form.text ? search() : featured())
    await nextTick()
    if (top) window.scrollTo(0, top)
    emit('ready')
})
</script>
<template>
    <div class="cookbook">
        <section class="hero">
            <img class="chef" width="380" height="295" src="/chef.svg" alt="" />
            <h1>Что приготовить?</h1>
            <p class="lead" id="hint">Выберите до трёх продуктов или введите их через запятую.</p>
            <form class="finder" @submit.prevent="search()">
                <div class="inputbox" :class="{ invalid: issue }">
                    <Search :size="23" />
                    <div class="query">
                        <input
                            v-model="form.text"
                            aria-label="Ингредиенты через запятую"
                            :placeholder="issue || 'Курица, рис'"
                            @pointerdown="issue = ''"
                            @keydown="issue = ''"
                            :aria-invalid="!!issue"
                            aria-describedby="hint"
                            @input="issue = ''"
                        />
                        <span v-if="issue && form.text" class="prompt" aria-hidden="true">{{
                            issue
                        }}</span>
                    </div>
                    <button
                        type="button"
                        class="erase"
                        v-if="form.text"
                        :disabled="loading"
                        @click="clear"
                        aria-label="Очистить поиск"
                    >
                        <X :size="18" />
                    </button>
                </div>
                <button class="primary" aria-label="Найти рецепты" :disabled="loading">
                    <span>Найти<span class="long-label"> рецепты</span></span> <ArrowRight :size="19" />
                </button>
                <div class="chips" role="group" aria-label="Быстрый выбор продуктов">
                    <button
                        v-for="item in ingredients"
                        :key="item"
                        type="button"
                        :aria-pressed="names().includes(item)"
                        @click="toggle(item)"
                    >
                        <Check v-if="names().includes(item)" :size="15" /><Plus v-else :size="15" />{{
                            item
                        }}
                    </button>
                </div>
                <p v-if="issue" class="sr-only" role="alert">{{ issue }}</p>
            </form>
        </section>
        <section class="results" :aria-busy="loading">
            <div class="heading">
                <h2 v-if="!submitted.length">Идеи на сегодня</h2>
                <h2 v-else>{{ results?.total === 1 ? 'Подходящий рецепт' : 'Подходящие рецепты' }}</h2>
                <b class="sr-only" v-if="submitted.length && results && !error && !loading" role="status"
                    >Найдено рецептов {{ results.total }}</b
                >
                <button
                    class="filter"
                    type="button"
                    :class="{ applied: limits.length }"
                    :disabled="loading"
                    aria-haspopup="dialog"
                    @click="filters = true"
                >
                    <SlidersHorizontal :size="17" />КБЖУ
                </button>
                <ChoiceBar
                    v-if="results?.total > 1 && results.total <= 12 && !error"
                    label="Сортировка рецептов"
                    v-model="sort"
                    :options="[
                        ['match', 'По порядку'],
                        ['time', 'Быстрее'],
                        ['kcal', 'Меньше ккал'],
                    ]"
                    @update:model-value="rememberSort"
                />
            </div>
            <div class="limits" v-if="limits.length">
                <button
                    v-for="limit in limits"
                    :key="limit.key"
                    :disabled="loading"
                    :aria-label="'Убрать ограничение ' + limit.text"
                    @click="applyLimits({ [limit.key]: '' })"
                >
                    {{ limit.text }} <X :size="15" />
                </button>
            </div>
            <NutritionFilters
                v-if="filters"
                :values="{
                    minKcal: form.minKcal,
                    kcal: form.kcal,
                    protein: form.protein,
                    maxProtein: form.maxProtein,
                }"
                @close="applyLimits"
            />
            <p v-if="results?.warning && results.warning !== 'NO_MATCH' && !loading">
                {{ results.warning }}
            </p>
            <AsyncBoundary
                :loading="loading"
                :error="error"
                :empty="!results?.items.length"
                :action="
                    results?.suggest_reset_filters ? 'Сбросить фильтры' : 'Попробовать курицу с рисом'
                "
                @retry="submitted.length ? search(offset) : featured()"
                @reset="reset"
            >
                <template #loading>
                    <div
                        class="cards"
                        :class="{ pair: dishes.length === 2, single: dishes.length === 1 }"
                    >
                        <div
                            class="card-shell"
                            v-for="i in dishes.length ||
                            (submitted.length ? 3 : Object.keys(photos).length)"
                            :key="i"
                        >
                            <div v-if="showPhotos" class="plate bone"></div>
                            <div class="dish-info">
                                <div class="bone line"></div>
                                <div class="bone line short"></div>
                            </div>
                        </div>
                    </div>
                </template>
                <TransitionGroup
                    tag="div"
                    name="dish"
                    class="cards"
                    :class="{ single: dishes.length === 1, pair: dishes.length === 2 }"
                >
                    <RouterLink
                        v-for="item in dishes"
                        :key="item.id"
                        class="card"
                        :data-recipe="item.id"
                        :to="{
                            path: '/recipe/' + item.id,
                            query: submitted.length ? { have: submitted.join(',') } : {},
                        }"
                    >
                        <FoodArt :id="item.id" />
                        <div class="dish-info">
                            <h3>{{ item.title }}</h3>
                            <div class="cardtop">
                                <span><Clock :size="16" />{{ item.cooking_time_min }} мин</span>
                                <span v-if="item.nutrition_per_portion && dishes.length !== 1"
                                    ><Flame :size="16" />{{
                                        Number(
                                            item.nutrition_per_portion.kcal.toFixed(1),
                                        ).toLocaleString('ru')
                                    }}
                                    ккал</span
                                >
                            </div>
                            <template v-if="dishes.length === 1">
                                <p class="small">На одну порцию</p>
                                <NutritionStrip :value="item.nutrition_per_portion" />
                            </template>
                            <template v-if="submitted.length">
                                <p v-if="item.missing_ingredients.length">
                                    <ShoppingBasket :size="16" />Докупить
                                    <strong>{{
                                        item.missing_ingredients.map((i) => i.name).join(', ')
                                    }}</strong>
                                </p>
                                <p v-else><Check :size="17" />Всё есть дома</p>
                            </template>
                            <span class="open-recipe" v-if="dishes.length === 1"
                                >Открыть рецепт <ArrowRight :size="17"
                            /></span>
                        </div>
                        <span v-if="dishes.length > 1" class="card-arrow" aria-hidden="true"
                            ><ArrowRight :size="20"
                        /></span>
                    </RouterLink>
                </TransitionGroup>
                <nav v-if="results?.total > 12">
                    <button class="outline" :disabled="!offset" @click="search(offset - 12)">
                        Назад</button
                    ><button
                        class="outline"
                        :disabled="offset + 12 >= results.total"
                        @click="search(offset + 12)"
                    >
                        Далее
                    </button>
                </nav>
            </AsyncBoundary>
        </section>
    </div>
</template>
