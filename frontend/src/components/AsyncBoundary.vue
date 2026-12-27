<script setup>
import { ref, watch } from 'vue'
const props = defineProps({
    loading: Boolean,
    error: Error,
    empty: Boolean,
    emptyText: { type: String, default: 'Ничего не найдено' },
    action: { type: String, default: 'Сбросить фильтры' },
})
defineEmits(['retry', 'reset'])
// Занимаем место сразу, но не мигаем скелетоном при быстром ответе.
const show = ref(false)
watch(
    () => props.loading,
    (loading, _, onCleanup) => {
        show.value = false
        if (!loading) return
        const id = setTimeout(() => {
            show.value = true
        }, 160)
        onCleanup(() => clearTimeout(id))
    },
    { immediate: true },
)
</script>
<template>
    <div v-if="loading" role="status">
        <span class="sr-only">Загружаем…</span>
        <div aria-hidden="true" :style="{ visibility: show ? 'visible' : 'hidden' }">
            <slot name="loading">
                <div class="bone line"></div>
                <div class="bone line short"></div>
            </slot>
        </div>
    </div>
    <div v-else-if="error" role="alert" class="notice error">
        {{ error.message }}
        <button v-if="error.retryable" class="link" @click="$emit('retry')">Повторить</button>
    </div>
    <div v-else-if="empty" class="notice" role="status">
        {{ emptyText }}
        <button class="link" @click="$emit('reset')">{{ action }}</button>
    </div>
    <slot v-else />
</template>
