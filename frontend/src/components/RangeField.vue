<script setup>
import { computed, ref } from 'vue'
const props = defineProps({ name: String, unit: String, marks: Array, ceiling: Number })
const low = defineModel('low')
const high = defineModel('high')
const scale = ref(Math.max(props.ceiling, Number(low.value), Number(high.value)))
const min = computed(() => Number(low.value) || 0)
const max = computed(() => Number(high.value) || scale.value)
const invalid = computed(() => min.value > max.value)
const stops = computed(() => {
    if (scale.value <= props.ceiling) return [0, ...props.marks, scale.value]
    // Для чисел за обычной шкалой деления должны оставаться читаемыми.
    const interval = Math.ceil(scale.value / 4)
    return [0, interval, interval * 2, interval * 3, scale.value]
})
const percent = (value) => (100 * value) / scale.value + '%'
const active = ref(0)
let dragging
function extend(value) {
    scale.value = Math.min(100000, Math.max(scale.value, Math.ceil(value || 0)))
}
function fromKeyboard(index, input) {
    set(index, input.valueAsNumber)
    // Если бегунки встретились, браузер уже сдвинул бегунок, а модель не изменилась.
    input.value = index === 0 ? min.value : max.value
}
function set(index, value) {
    if (index === 0) low.value = Math.min(value, max.value) || ''
    else high.value = value === scale.value ? '' : Math.max(1, min.value, value)
}
// Ввод с клавиатуры остаётся точным. Мышь и касание притягиваются к отметке в радиусе 9 px.
function slide(e) {
    const rect = e.currentTarget.getBoundingClientRect()
    const x = Math.max(0, Math.min(e.clientX - rect.left, rect.width))
    const raw = (x / rect.width) * scale.value
    if (e.type === 'pointerdown') {
        if (!e.isPrimary || e.button !== 0) return
        e.currentTarget.setPointerCapture(e.pointerId)
        dragging = e.pointerId
        const inside = raw > min.value && raw < max.value
        const thumbDistance =
            (Math.min(Math.abs(raw - min.value), Math.abs(raw - max.value)) * rect.width) / scale.value
        // Когда заполнена только одна граница, свободная отметка задаёт вторую.
        if (inside && thumbDistance > 12 && Boolean(low.value) !== Boolean(high.value)) {
            active.value = low.value ? 1 : 0
        } else active.value = raw < (min.value + max.value) / 2 ? 0 : 1
        if (e.pointerType === 'touch') document.activeElement?.blur()
        else e.currentTarget.querySelectorAll('input')[active.value].focus({ preventScroll: true })
    }
    if (dragging !== e.pointerId) return
    const near = stops.value.find((v) => Math.abs((v / scale.value) * rect.width - x) <= 9)
    set(active.value, near ?? Math.round(raw))
}
</script>
<template>
    <fieldset class="range-field">
        <legend>
            {{ name }} <span>· {{ unit }}</span>
        </legend>
        <div class="bounds">
            <label
                >От<input
                    type="number"
                    min="1"
                    max="100000"
                    inputmode="numeric"
                    :aria-label="name + ' от, ' + unit"
                    placeholder="0"
                    v-model.number="low"
                    @input="extend($event.target.valueAsNumber)"
            /></label>
            <label
                >До<input
                    type="number"
                    min="1"
                    max="100000"
                    inputmode="numeric"
                    :aria-label="name + ' до, ' + unit"
                    placeholder="∞"
                    v-model.number="high"
                    @input="extend($event.target.valueAsNumber)"
                    :aria-invalid="invalid"
            /></label>
        </div>
        <div
            class="rail"
            :style="{ '--start': percent(min), '--end': percent(max) }"
            @pointerdown.prevent="slide"
            @pointermove="slide"
            @lostpointercapture="dragging = undefined"
        >
            <div class="line"></div>
            <span
                v-for="(mark, i) in stops"
                :key="mark"
                :style="{ left: percent(mark) }"
                aria-hidden="true"
                >{{ i === stops.length - 1 ? '∞' : mark }}</span
            >
            <input
                v-for="(value, i) in [min, max]"
                :key="i"
                type="range"
                min="0"
                :max="scale"
                :value="value"
                :aria-label="name + (i ? ' до' : ' от') + ' — ползунок'"
                :aria-valuetext="(i ? high : low) ? value + ' ' + unit : 'Без ограничения'"
                @input="fromKeyboard(i, $event.target)"
                @focus="active = i"
                :class="{ active: active === i }"
            />
        </div>
        <p v-if="invalid" role="alert">Значение «от» больше «до».</p>
    </fieldset>
</template>
<style scoped>
.range-field {
    margin: 19px 0 0;
    min-width: 0;
}
legend {
    padding: 0;
    font-size: 17px;
    font-weight: 700;
    line-height: 24px;
}
legend span {
    font-size: 14px;
    color: var(--muted);
    font-weight: 500;
}
.bounds {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin: 9px 0 2px;
}
.bounds label {
    display: flex;
    align-items: center;
    padding: 0 12px;
    color: var(--muted);
    border: 1px solid var(--outline);
    border-radius: 14px;
}
.bounds input {
    border: 0;
    padding: 8px 0;
    color: var(--ink);
    font-weight: 640;
    appearance: textfield;
    text-align: right;
}
.bounds input::-webkit-inner-spin-button {
    appearance: none;
}
.bounds label:focus-within {
    outline: 2px solid var(--focus);
    outline-offset: 1px;
}
.bounds input:focus {
    outline: none;
}
.rail {
    height: 56px;
    position: relative;
    margin: 0 13px;
    touch-action: none;
    -webkit-tap-highlight-color: transparent;
    cursor: pointer;
    user-select: none;
}
.line {
    position: absolute;
    inset: 18px 0 auto;
    height: 6px;
    border-radius: 4px;
    background: linear-gradient(
        to right,
        var(--line) var(--start),
        var(--yellow) var(--start) var(--end),
        var(--line) var(--end)
    );
}
.rail::before {
    content: '';
    position: absolute;
    inset: 0 -13px;
}
.rail span {
    position: absolute;
    top: 33px;
    transform: translateX(-50%);
    font-size: 12px;
    color: var(--muted);
    font-variant-numeric: tabular-nums;
}
.rail span:before {
    content: '';
    position: absolute;
    left: 50%;
    top: -12px;
    transform: translate(-50%, -50%);
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: #61563c;
}
.rail input {
    position: absolute;
    top: 0;
    left: -12px;
    width: calc(100% + 24px);
    height: 42px;
    padding: 0;
    border: none;
    background: transparent;
    appearance: none;
    margin: 0;
    pointer-events: none;
}
.rail input.active {
    z-index: 1;
}
.rail input::-webkit-slider-thumb {
    appearance: none;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    border: 3px solid var(--ink);
    background: var(--panel);
    box-shadow: 0 2px 6px #0002;
}
.rail input::-moz-range-thumb {
    box-sizing: border-box;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    border: 3px solid var(--ink);
    background: var(--panel);
}
.rail:has(input:focus-visible) {
    outline: 2px solid var(--focus);
    outline-offset: -1px;
    border-radius: 8px;
}
.rail input:focus-visible {
    outline: none;
}
.rail input:focus-visible::-webkit-slider-thumb {
    outline: 3px solid var(--focus);
    outline-offset: 2px;
}
.rail input:focus-visible::-moz-range-thumb {
    outline: 3px solid var(--focus);
    outline-offset: 2px;
}
p {
    font-size: 14px;
    color: var(--danger);
}
</style>
