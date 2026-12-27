<script setup>
import RangeField from './RangeField.vue'
import { reactive, computed } from 'vue'
import { X, SlidersHorizontal } from 'lucide-vue-next'
import { useDialog } from './useDialog'

const props = defineProps({ values: Object })
const emit = defineEmits(['close'])
const { dialog, closing, dismiss } = useDialog((value) => emit('close', value))
const draft = reactive({ ...props.values })
const invalid = computed(
    () =>
        (draft.kcal && draft.minKcal > draft.kcal) ||
        (draft.maxProtein && draft.protein > draft.maxProtein),
)
</script>
<template>
    <dialog
        ref="dialog"
        class="modal nutrition-filters"
        :class="{ closing }"
        aria-labelledby="limits-title"
        @click.self="dismiss()"
        @cancel.prevent="dismiss()"
    >
        <form class="modal-body" @submit.prevent="!invalid && dismiss({ ...draft })">
            <div class="modal-head">
                <div><SlidersHorizontal :size="19" />КБЖУ</div>
                <button class="dismiss" type="button" aria-label="Закрыть" @click="dismiss()">
                    <X :size="20" />
                </button>
            </div>
            <h2 id="limits-title">Фильтры на порцию</h2>
            <RangeField
                name="Калории"
                unit="ккал"
                v-model:low="draft.minKcal"
                v-model:high="draft.kcal"
                :ceiling="1200"
                :marks="[300, 500, 700, 900]"
            />
            <RangeField
                name="Белок"
                unit="г"
                v-model:low="draft.protein"
                v-model:high="draft.maxProtein"
                :ceiling="100"
                :marks="[20, 30, 40, 60, 80]"
            />
            <div class="actions">
                <button
                    type="button"
                    class="outline"
                    aria-label="Сбросить фильтры"
                    @click="draft.kcal = draft.protein = draft.minKcal = draft.maxProtein = ''"
                >
                    Сбросить
                </button>
                <button class="primary" :disabled="!!invalid">Применить</button>
            </div>
        </form>
    </dialog>
</template>
<style scoped>
.nutrition-filters {
    max-width: 460px;
}
.actions {
    display: flex;
    align-items: center;
    margin-top: 21px;
    gap: 12px;
}
.actions button {
    margin: 0;
    min-height: 48px;
}
.actions .primary {
    flex: 1;
}
@media (max-width: 370px) {
    .actions button {
        padding-inline: 13px;
        font-size: 14px;
    }
}
</style>
