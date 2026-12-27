<script setup>
defineProps({ value: Object, factor: { type: Number, default: 1 } })
</script>
<template>
    <dl
        v-if="value"
        class="nutrition"
        :aria-label="factor === 1 ? 'На одну порцию' : 'На всё блюдо'"
        aria-live="polite"
    >
        <div
            v-for="([key, label], index) in [
                ['kcal', 'ккал'],
                ['protein_g', 'белки'],
                ['fat_g', 'жиры'],
                ['carbs_g', 'углеводы'],
            ]"
            :key="key"
        >
            <dt>{{ label }}</dt>
            <dd :key="factor" class="amount">
                {{ Number((value[key] * factor).toFixed(1)).toLocaleString('ru')
                }}{{ index ? ' г' : '' }}
            </dd>
        </div>
    </dl>
    <p v-else>КБЖУ временно недоступно</p>
</template>
