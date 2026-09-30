<template>
  <div class="flex flex-col items-center px-4 py-10 text-center" :role="tone === 'error' ? 'alert' : 'status'">
    <div class="grid h-16 w-16 place-items-center rounded-3xl shadow-soft"
      :class="tone === 'error' ? 'bg-red-50 text-red-600' : tone === 'warning' ? 'bg-amber-50 text-amber-700' : 'bg-hero text-brand-600'">
      <Icon :name="icon" :size="30" />
    </div>
    <h2 class="mt-4 text-lg font-bold">{{ title }}</h2>
    <p v-if="text" class="mt-1.5 max-w-sm text-muted">{{ text }}</p>
    <div v-if="$slots.default" class="mt-6 flex flex-wrap justify-center gap-2"><slot /></div>
  </div>
</template>

<script setup>
import Icon from './Icon.vue'
defineProps({ icon: { type: String, default: 'info' }, title: String, text: String, tone: { type: String, default: 'info' } })
</script>
