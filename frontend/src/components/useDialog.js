import { ref, onBeforeUnmount, onMounted, nextTick } from 'vue'

// Сначала завершаем затемнение. Нативный dialog сам возвращает фокус.
export function useDialog(onClose) {
    const dialog = ref(null)
    const closing = ref(false)
    onMounted(() => dialog.value.showModal())
    onBeforeUnmount(() => dialog.value.close())
    async function dismiss(result) {
        if (closing.value) return
        closing.value = true
        await nextTick()
        await Promise.allSettled(dialog.value.getAnimations().map((a) => a.finished))
        if (dialog.value) onClose(result)
    }
    return { dialog, closing, dismiss }
}
