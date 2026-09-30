<template>
  <component :is="to ? RouterLink : href ? 'a' : 'button'" v-bind="elementAttrs" :aria-busy="loading || undefined" class="btn"
    :class="[variants[variant], sizes[size], block && 'w-full', circle && 'ps-1.5']">
    <span v-if="loading" :class="circle ? 'grid h-9 w-9 place-items-center rounded-full bg-white/15' : ''" aria-hidden="true">
      <span class="block h-5 w-5 animate-spin rounded-full border-2 border-current border-t-transparent"></span>
    </span>
    <span v-else-if="icon && circle" class="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-grad text-white shadow-inner" aria-hidden="true">
      <Icon :name="icon" :size="18" />
    </span>
    <Icon v-else-if="icon" :name="icon" :size="size === 'sm' ? 16 : 20" />
    <span><slot /></span>
    <Icon v-if="iconEnd && !loading" :name="iconEnd" :size="18" />
  </component>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import Icon from './Icon.vue'
const props = defineProps({
  variant: { type: String, default: 'primary' }, // primary | brand | secondary | ghost | danger | light
  size: { type: String, default: 'md' },
  type: { type: String, default: 'button' },
  icon: String,
  iconEnd: String,
  loading: Boolean,
  disabled: Boolean,
  block: Boolean,
  to: [String, Object],
  href: String,
})
// Website-style pill: ink button with the icon in a gradient circle (md/lg primary only).
const circle = computed(() => props.variant === 'primary' && props.size !== 'sm' && !!(props.icon || props.loading))
// Only the attributes each element needs: an explicit href=undefined would erase RouterLink's href.
const elementAttrs = computed(() =>
  props.to ? { to: props.to } : props.href ? { href: props.href } : { type: props.type, disabled: props.disabled || props.loading },
)
const variants = {
  primary: 'bg-cta text-white shadow-lg shadow-cta/20 hover:bg-cta-hover',
  brand: 'bg-cta text-white shadow-md shadow-cta/25 hover:bg-cta-hover',
  secondary: 'border border-line bg-surface text-ink hover:border-brand-500 hover:text-brand-700',
  ghost: 'text-brand-700 hover:bg-brand-50',
  danger: 'border border-red-200 bg-surface text-red-700 hover:bg-red-50',
  light: 'bg-white text-[#0A1B2E] shadow-lg hover:bg-[#EEF6FC]', // only used on coloured cards
}
const sizes = { sm: 'min-h-[40px] px-4 text-sm', md: 'min-h-[50px] px-5', lg: 'min-h-[58px] px-7 text-lg' }
</script>
