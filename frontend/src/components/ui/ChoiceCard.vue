<template>
  <button type="button" role="radio" :aria-checked="selected"
    class="group flex w-full items-center gap-3 rounded-[20px] border-[1.5px] bg-surface p-4 text-start transition duration-200 active:scale-[.99]"
    :class="selected ? 'border-brand-600 bg-brand-50 shadow-soft ring-4 ring-brand-500/15' : 'border-line hover:-translate-y-0.5 hover:border-brand-500 hover:shadow-soft'"
    :disabled="disabled">
    <slot name="leading" />
    <span class="min-w-0 flex-1">
      <span class="block font-bold leading-snug">{{ title }}</span>
      <span v-if="subtitle" class="mt-0.5 block text-sm text-muted">{{ subtitle }}</span>
      <slot />
    </span>
    <span class="grid h-6 w-6 shrink-0 place-items-center rounded-full border-2 transition"
      :class="selected ? 'border-cta bg-cta text-white' : 'border-line group-hover:border-brand-500'" aria-hidden="true">
      <Icon v-if="selected" name="check" :size="14" :stroke="3" />
    </span>
  </button>
</template>

<script setup>
import Icon from './Icon.vue'
defineProps({ title: String, subtitle: String, selected: Boolean, disabled: Boolean })
</script>
