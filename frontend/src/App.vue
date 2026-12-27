<script setup>
import { Sun, Moon, Plus, LogOut, Image, ImageOff } from 'lucide-vue-next'
import { ref, shallowRef, nextTick, watch, provide } from 'vue'
import { useRouter } from 'vue-router'
import { logout, signedIn } from './api/client'
const router = useRouter(),
    page = shallowRef(router.resolve('/')),
    opener = ref(null),
    error = ref('')
function preference(key, disabled) {
    try {
        return ref(localStorage.getItem(key) !== disabled)
    } catch {
        return ref(true)
    }
}
const light = preference('recipes-theme', 'dark')
const showPhotos = preference('recipes-photos', 'off')
provide('showPhotos', showPhotos)
const root = document.documentElement
function applyTheme() {
    root.dataset.theme = light.value ? 'light' : 'dark'
    document.querySelector('meta[name="theme-color"]').content = light.value ? '#242428' : '#14151b'
}
applyTheme()

// Один переход всей страницы вместо отдельных анимаций текста, фона и рамок.
let appearance
let fadeTimer
function toggleDisplay(setting) {
    const photos = setting === 'photos'
    const option = photos ? showPhotos : light
    const next = !option.value
    const values = photos ? ['on', 'off'] : ['light', 'dark']
    try {
        localStorage.setItem('recipes-' + setting, next ? values[0] : values[1])
    } catch {
        /* Настройка останется до закрытия страницы. */
    }
    function apply() {
        option.value = next
        if (!photos) applyTheme()
        return nextTick()
    }
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return apply()
    if (!document.startViewTransition) {
        if (!photos) {
            root.classList.add('theme-fade')
            clearTimeout(fadeTimer)
            fadeTimer = setTimeout(() => root.classList.remove('theme-fade'), 300)
        }
        return apply()
    }
    root.classList.add('appearance')
    const transition = document.startViewTransition(apply)
    appearance = transition
    transition.finished.finally(() => {
        if (appearance === transition) root.classList.remove('appearance')
    })
}
async function leave() {
    try {
        await logout()
        error.value = ''
    } catch {
        error.value = 'Сервер не подтвердил выход. Повторите выход после восстановления связи.'
    }
    router.push('/')
}
function cardPhoto(id) {
    return Array.from(document.querySelectorAll('.card'))
        .find((el) => el.dataset.recipe === id)
        ?.querySelector('.plate')
}
// Обе страницы сообщают, когда загружены данные и восстановлена прокрутка.
let ready
function onReady() {
    ready?.()
}
async function changePage(to, from) {
    const opening = !!to.params.id
    let photo = opening ? cardPhoto(to.params.id) : null
    if (photo) photo.style.viewTransitionName = 'recipe-photo'
    const transition = document.startViewTransition(async () => {
        if (router.currentRoute.value !== to) return
        const loaded = new Promise((resolve) => {
            ready = resolve
        })
        page.value = to
        window.scrollTo(0, 0)
        // Медленная сеть не должна надолго задерживать показ следующей страницы.
        await Promise.race([loaded, new Promise((resolve) => setTimeout(resolve, 300))])
        await nextTick()
        if (!opening && router.currentRoute.value === to) {
            photo = cardPhoto(from.params.id)
            if (photo) photo.style.viewTransitionName = 'recipe-photo'
        }
    })
    await transition.updateCallbackDone
    ready = undefined
    // Имя нужно до второго снимка, включая возврат к списку.
    transition.ready
        .catch(() => {})
        .finally(() => {
            if (photo) photo.style.viewTransitionName = ''
        })
}
// Диалог меняет адрес, но поиск или открытый рецепт остаются на месте.
watch(
    router.currentRoute,
    async (to, from) => {
        if (!to.matched.length || to.meta.author) return
        const returning = from?.meta.author && page.value.fullPath === to.fullPath
        const betweenPages =
            from?.matched.length &&
            ((to.params.id && from.path === '/') || (from.params.id && to.path === '/'))
        if (
            betweenPages &&
            document.startViewTransition &&
            !matchMedia('(prefers-reduced-motion: reduce)').matches
        ) {
            await changePage(to, from)
            if (router.currentRoute.value !== to) return
        } else {
            page.value = to
            if (to.params.id && !returning) window.scrollTo(0, 0)
        }
        if (!from?.matched.length) return
        await nextTick()
        if (returning) opener.value?.$el.focus({ preventScroll: true })
        else document.querySelector('main')?.focus({ preventScroll: true })
    },
    { immediate: true },
)
</script>
<template>
    <a href="#main" class="skip" @click.prevent="$refs.main.focus()">К содержанию</a>
    <header class="top wrap">
        <RouterLink class="brand" to="/" aria-label="Вкусно без точки"
            ><img src="/mark.svg" width="48" height="46" alt="" /><span
                >Вкусно без&nbsp;точки</span
            ></RouterLink
        >
        <nav>
            <button
                type="button"
                class="display-toggle theme"
                :aria-label="light ? 'Включить тёмную тему' : 'Включить светлую тему'"
                :title="light ? 'Тёмная тема' : 'Светлая тема'"
                @click="toggleDisplay('theme')"
            >
                <Moon v-if="light" :size="20" /><Sun v-else :size="20" />
            </button>
            <button
                type="button"
                class="display-toggle photos"
                :aria-label="showPhotos ? 'Скрыть фотографии' : 'Показать фотографии'"
                :title="showPhotos ? 'Скрыть фотографии' : 'Показать фотографии'"
                @click="toggleDisplay('photos')"
            >
                <Image v-if="showPhotos" :size="20" /><ImageOff v-else :size="20" />
            </button>
            <RouterLink ref="opener" to="/draft" class="outline" aria-haspopup="dialog"
                ><Plus :size="18" />Мой рецепт</RouterLink
            >
            <button v-if="signedIn || error" class="outline" aria-label="Выйти" @click="leave">
                <LogOut :size="18" />
            </button>
        </nav>
    </header>
    <main id="main" ref="main" tabindex="-1" class="wrap" :class="{ sheet: page.path !== '/' }">
        <p v-if="error" role="alert">{{ error }}</p>
        <RouterView :route="page" :key="page.fullPath" @ready="onReady" />
    </main>
    <RouterView name="author" />
</template>
