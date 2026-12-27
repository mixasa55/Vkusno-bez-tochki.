<script setup>
import { inject, ref, onMounted, onBeforeUnmount, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeft, Check, MapPin, Clock, UsersRound, ShoppingBasket, ChefHat } from 'lucide-vue-next'
import AsyncBoundary from '../components/AsyncBoundary.vue'
import { photos } from '../menu'
import FoodArt from '../components/FoodArt.vue'
import ChoiceBar from '../components/ChoiceBar.vue'
import NutritionStrip from '../components/NutritionStrip.vue'
import { api, signedIn } from '../api/client'
const showPhotos = inject('showPhotos', true)
const router = useRouter()
const emit = defineEmits(['ready'])
function returnToSearch() {
    if (history.state?.back === '/') router.back()
    else router.push('/')
}
const route = router.currentRoute.value,
    recipe = ref(null),
    instructions = ref(null),
    offers = ref([])
const err = ref(null),
    stepsErr = ref(null),
    priceErr = ref(null)
const busy = ref(true),
    cooking = ref(true),
    pricing = ref(false),
    geo = ref('')
const done = ref([])
const portions = computed(() => {
    const n = recipe.value.servings
    const unit = { one: 'порция', few: 'порции', many: 'порций' }[new Intl.PluralRules('ru').select(n)]
    return n + ' ' + unit
})
const basis = ref('portion')
const names = String(route.query.have || '').split(',')
const missing = computed(
    () =>
        recipe.value?.ingredients.filter(
            (i) => !names.includes(recipe.value.ingredient_names[i.ingredient_id]),
        ) || [],
)
const path = '/recipes/' + encodeURIComponent(route.params.id)
async function steps() {
    cooking.value = true
    stepsErr.value = null
    try {
        instructions.value = (await api(path + '/steps', 'Steps', { auth: signedIn.value })).steps
    } catch (e) {
        stepsErr.value = e
    } finally {
        cooking.value = false
    }
}
async function prices(coords) {
    pricing.value = true
    priceErr.value = null
    const query = new URLSearchParams({
        ingredients: missing.value.map((i) => i.ingredient_id).join(','),
    })
    if (coords) {
        query.set('lat', coords.latitude)
        query.set('lon', coords.longitude)
    }
    try {
        offers.value = (await api('/prices?' + query, 'Prices')).items
    } catch (e) {
        priceErr.value = e
    } finally {
        pricing.value = false
    }
}
const locating = ref(false)
const nearby = ref(false)
let disposed = false
onBeforeUnmount(() => {
    disposed = true
})
function allShops() {
    nearby.value = false
    geo.value = ''
    prices()
}
function locate() {
    if (locating.value || pricing.value) return
    if (!window.isSecureContext || !navigator.geolocation) {
        geo.value = window.isSecureContext
            ? 'Браузер не поддерживает геолокацию.'
            : 'Для геолокации откройте сайт через HTTPS или localhost.'
        return
    }
    locating.value = true
    geo.value = ''
    navigator.geolocation.getCurrentPosition(
        ({ coords }) => {
            if (disposed) return
            locating.value = false
            nearby.value = true
            geo.value = 'Радиус поиска — 2 км'
            prices(coords)
        },
        ({ code }) => {
            if (disposed) return
            locating.value = false
            geo.value =
                {
                    1: 'Доступ к геолокации закрыт. Проверьте разрешения сайта и системы.',
                    2: 'Браузер не смог определить координаты. Проверьте службы геолокации устройства.',
                    3: 'За 15 секунд координаты не получены. Попробуйте ещё раз.',
                }[code] || 'Не удалось получить координаты.'
        },
        { timeout: 15000, maximumAge: 60000 },
    )
}
async function load() {
    busy.value = true
    err.value = null
    try {
        recipe.value = await api(path, 'RecipeResponse', { auth: signedIn.value })
        steps()
        if (missing.value.length) prices()
    } catch (e) {
        err.value = e
    } finally {
        busy.value = false
        emit('ready')
    }
}
onMounted(load)
</script>
<template>
    <button class="back" @click="returnToSearch"><ArrowLeft :size="18" />К поиску</button>
    <AsyncBoundary
        :loading="busy"
        :error="err"
        :empty="!recipe"
        empty-text="Рецепт не найден"
        action="К поиску"
        @retry="load"
        @reset="$router.push('/')"
    >
        <template #loading>
            <div class="recipe">
                <div class="summary">
                    <div v-if="showPhotos && photos[route.params.id]" class="plate bone"></div>
                    <div class="overview">
                        <div class="bone line title"></div>
                        <div class="bone line short"></div>
                        <div class="bone stats"></div>
                    </div>
                </div>
                <div class="columns">
                    <div v-for="i in 2" :key="i" class="panel">
                        <div class="bone line short"></div>
                        <div class="bone line" v-for="j in 3" :key="j"></div>
                    </div>
                </div>
            </div>
        </template>
        <template v-if="recipe">
            <article class="recipe">
                <section class="summary">
                    <FoodArt :id="recipe.id" />
                    <div class="overview">
                        <p v-if="route.query.draft" class="eyebrow">Личный черновик</p>
                        <h1>{{ recipe.title }}</h1>
                        <p class="meta">
                            <span><Clock :size="17" />{{ recipe.cooking_time_min }} мин</span>
                            <span><UsersRound :size="17" />{{ portions }}</span>
                        </p>
                        <div class="facts">
                            <div class="fact-head">
                                <h2>КБЖУ</h2>
                                <ChoiceBar
                                    v-if="recipe.nutrition_per_portion && recipe.servings > 1"
                                    v-model="basis"
                                    label="Расчёт КБЖУ"
                                    :options="[
                                        ['portion', 'На порцию'],
                                        ['all', 'На всё блюдо'],
                                    ]"
                                />
                            </div>
                            <NutritionStrip
                                :value="recipe.nutrition_per_portion"
                                :factor="basis === 'all' ? recipe.servings : 1"
                            />
                        </div>
                    </div>
                </section>
                <div class="columns">
                    <div>
                        <section class="panel">
                            <div class="panel-top">
                                <h2>Ингредиенты</h2>
                                <span>{{ portions }}</span>
                            </div>
                            <ul class="lines">
                                <li v-for="item in recipe.ingredients" :key="item.ingredient_id">
                                    <span
                                        >{{ recipe.ingredient_names[item.ingredient_id] }}
                                        <small v-if="route.query.have && missing.includes(item)"
                                            >докупить</small
                                        ></span
                                    ><b>{{ item.amount_g }} г</b>
                                </li>
                            </ul>
                        </section>
                        <section class="panel">
                            <h2>
                                <ShoppingBasket :size="22" />{{
                                    route.query.have ? 'Что докупить' : 'Цены на продукты'
                                }}
                            </h2>
                            <p v-if="!missing.length">Всё есть дома. Можно готовить!</p>
                            <template v-else>
                                <p class="small">Демонстрационные цены за упаковку</p>
                                <div class="location">
                                    <button
                                        class="link"
                                        :disabled="pricing || locating"
                                        @click="nearby ? allShops() : locate()"
                                    >
                                        <MapPin :size="16" />{{
                                            locating
                                                ? 'Ищем рядом…'
                                                : nearby
                                                  ? 'Все магазины'
                                                  : 'Магазины рядом'
                                        }}
                                    </button>
                                    <p v-if="geo || locating" class="small" role="status">
                                        {{ locating ? 'Определяем местоположение…' : geo
                                        }}<template v-if="geo && !nearby">
                                            Показаны все магазины.</template
                                        >
                                    </p>
                                </div>
                                <AsyncBoundary
                                    :loading="pricing && !offers.length"
                                    :empty="!offers.length"
                                    :error="priceErr"
                                    :empty-text="
                                        nearby
                                            ? 'В радиусе 2 км нет цен на эти продукты'
                                            : 'Цены временно недоступны'
                                    "
                                    action="Проверить снова"
                                    @reset="nearby ? locate() : prices()"
                                    @retry="nearby ? locate() : prices()"
                                >
                                    <ul class="lines">
                                        <li v-for="item in missing" :key="item.ingredient_id">
                                            <span
                                                >{{ recipe.ingredient_names[item.ingredient_id]
                                                }}<br /><small>{{
                                                    offers.find(
                                                        (i) => i.ingredient_id === item.ingredient_id,
                                                    )?.store || 'Нет цены'
                                                }}</small></span
                                            >
                                            <b
                                                v-if="
                                                    offers.some(
                                                        (i) => i.ingredient_id === item.ingredient_id,
                                                    )
                                                "
                                                >{{
                                                    offers.find(
                                                        (i) => i.ingredient_id === item.ingredient_id,
                                                    ).value
                                                }}
                                                ₽</b
                                            >
                                        </li>
                                    </ul>
                                    <p class="small">
                                        Сбор цен
                                        {{ new Date(offers[0]?.collected_at).toLocaleString('ru') }}
                                    </p>
                                </AsyncBoundary></template
                            >
                        </section>
                    </div>
                    <section class="panel">
                        <div class="panel-top">
                            <h2>Как приготовить</h2>
                            <span v-if="instructions?.length" aria-live="polite"
                                >{{ done.length }} из {{ instructions.length }}</span
                            >
                        </div>
                        <div v-if="instructions?.length" class="progress" aria-hidden="true">
                            <div
                                :style="{ width: (done.length / instructions.length) * 100 + '%' }"
                            ></div>
                        </div>
                        <AsyncBoundary
                            :loading="cooking"
                            :error="stepsErr"
                            :empty="!instructions?.length"
                            empty-text="Инструкция пока не заполнена"
                            action="Другие рецепты"
                            @retry="steps"
                            @reset="$router.push('/')"
                        >
                            <ol>
                                <li v-for="item in instructions" :key="item.position">
                                    <label class="step"
                                        ><input
                                            type="checkbox"
                                            v-model="done"
                                            :value="item.position"
                                        /><b aria-hidden="true"
                                            ><Check
                                                v-if="done.includes(item.position)"
                                                :size="19"
                                            /><template v-else>{{ item.position }}</template></b
                                        ><span>{{ item.instruction }}</span></label
                                    >
                                </li>
                            </ol>
                            <p v-if="done.length === instructions.length" class="finished" role="status">
                                <ChefHat :size="21" />Готово! Приятного аппетита
                            </p>
                        </AsyncBoundary>
                    </section>
                </div>
            </article></template
        >
    </AsyncBoundary>
</template>
