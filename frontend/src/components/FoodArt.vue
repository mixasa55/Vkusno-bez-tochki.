<script setup>
import { inject, ref } from 'vue'
import { photos } from '../menu'
defineProps({ id: String })
const showPhotos = inject('showPhotos', true)
const loaded = ref(false)
const failed = ref(false)
</script>
<template>
    <div
        v-if="showPhotos && photos[id] && !failed"
        class="plate"
        :class="{ bone: !loaded }"
        aria-hidden="true"
    >
        <img
            width="1200"
            height="800"
            :src="'/food/' + photos[id] + '.webp'"
            alt=""
            @load="loaded = true"
            @error="failed = true"
        />
    </div>
</template>
