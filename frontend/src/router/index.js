import { createRouter, createWebHashHistory } from 'vue-router'
import SearchView from '../views/SearchView.vue'
import DetailView from '../views/DetailView.vue'
import AuthorView from '../views/AuthorView.vue'
import { signedIn, refresh } from '../api/client'
const router = createRouter({
    history: createWebHashHistory(),
    routes: [
        { path: '/', component: SearchView },
        {
            path: '/recipe/:id',
            component: DetailView,
            beforeEnter: async (to) => {
                if (to.query.draft && !signedIn.value) {
                    try {
                        await refresh()
                    } catch {
                        return '/login'
                    }
                }
            },
        },
        { path: '/login', components: { author: AuthorView }, meta: { author: true } },
        {
            path: '/draft',
            components: { author: AuthorView },
            meta: { author: true },
            beforeEnter: async () => {
                if (!signedIn.value) {
                    try {
                        await refresh()
                    } catch {
                        return '/login'
                    }
                }
            },
        },
        { path: '/:pathMatch(.*)*', redirect: '/' },
    ],
    scrollBehavior: (to, from, saved) => {
        if (to.meta.author || (from.meta.author && saved)) return false
        // При открытии блюда прокручиваем после снимка каталога.
        if (to.params.id || from.params.id) return false
        return { top: 0 }
    },
})
export default router
