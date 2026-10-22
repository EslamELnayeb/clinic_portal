<template>
  <!-- One fixed square frame for every doctor: photos fill it from the top (faces stay in view, never
       stretched); no photo or a photo that fails to load falls back to the initial / icon. -->
  <span class="relative grid shrink-0 place-items-center overflow-hidden rounded-2xl bg-brand-50 font-display font-bold text-white ring-1 ring-line"
    :style="showPhoto ? dim : { ...dim, background: bg }" aria-hidden="true">
    <img v-if="showPhoto" :src="src" alt="" class="absolute inset-0 h-full w-full object-cover object-top"
      :width="size" :height="size" loading="lazy" decoding="async" @error="failed = true" />
    <Icon v-else-if="icon" :name="icon" :size="size * 0.45" />
    <template v-else>{{ initial }}</template>
  </span>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import Icon from './Icon.vue'
const props = defineProps({ name: String, src: String, icon: String, size: { type: Number, default: 52 } })
const failed = ref(false)
watch(() => props.src, () => (failed.value = false))
const showPhoto = computed(() => !!props.src && !failed.value)
const dim = computed(() => ({ width: `${props.size}px`, height: `${props.size}px`, fontSize: `${props.size * 0.4}px` }))
const initial = computed(() => (props.name || '').replace(/^(د\.|dr\.?)\s*/i, '').trim().charAt(0).toUpperCase())
const PALETTE = ['#2a68a6', '#3b86c0', '#245f9e', '#8e5a85', '#5a7fa8', '#6a4c93']
const bg = computed(() => {
  const s = props.name || ''
  let h = 0
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0
  return `linear-gradient(135deg, ${PALETTE[h % PALETTE.length]}, ${PALETTE[(h + 2) % PALETTE.length]})`
})
</script>
