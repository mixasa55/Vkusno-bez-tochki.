<script setup>
defineProps({ label: String, options: Array })
const selection = defineModel({ type: String, required: true })
</script>
<template>
    <div
        role="radiogroup"
        :aria-label="label"
        class="choices"
        :style="{
            '--count': options.length,
            '--index': options.findIndex(([key]) => key === selection),
        }"
    >
        <label v-for="[key, text] in options" :key="key">
            <input v-model="selection" type="radio" :name="label" :value="key" />
            <span>{{ text }}</span>
        </label>
    </div>
</template>
<style scoped>
.choices {
    display: flex;
    max-width: 100%;
    min-width: 0;
    border-radius: 30px;
    background: var(--track, var(--line));
    padding: 4px;
    position: relative;
}
.choices::before {
    content: '';
    position: absolute;
    inset: 4px auto 4px 4px;
    border-radius: 24px;
    background: var(--thumb, var(--panel));
    box-shadow: 0 1px 5px #00000014;
    width: calc((100% - 8px) / var(--count));
    transform: translateX(calc(100% * var(--index)));
}
label {
    position: relative;
    flex: 1;
    min-width: 0;
    display: block;
}
input {
    position: absolute;
    inset: 0;
    margin: 0;
    height: 100%;
    cursor: pointer;
    opacity: 0;
}
span {
    display: block;
    text-align: center;
    font-size: 14px;
    padding: 9px 3px;
    border-radius: 24px;
    font-weight: 620;
    color: var(--ink);
    white-space: nowrap;
}
input:not(:checked) + span {
    color: var(--muted);
}
input:hover + span,
input:checked + span {
    color: var(--ink);
}
input:checked + span {
    color: var(--selected, var(--ink));
}
label:has(input:focus-visible) {
    outline: 3px solid var(--focus);
    outline-offset: 1px;
    border-radius: 24px;
}
input:focus-visible {
    outline: none;
}
@media (max-width: 780px) {
    span {
        font-size: clamp(12px, 3.38vw, 14px);
        padding: 9px 1px;
    }
}
@media (prefers-reduced-motion: no-preference) {
    span {
        transition: color 190ms ease;
    }
    .choices::before {
        transition: transform 280ms cubic-bezier(0.22, 0.8, 0.24, 1);
    }
}
</style>
