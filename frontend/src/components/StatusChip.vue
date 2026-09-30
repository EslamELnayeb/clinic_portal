<template>
  <span class="chip" :class="tone">{{ statusLabel(status) }}</span>
</template>

<script setup>
import { computed } from 'vue'
import { statusLabel } from '@/i18n'

const props = defineProps({ status: String })
const tone = computed(() => ({
  Scheduled: 'bg-brand-100 text-brand-700',
  Waiting: 'bg-amber-100 text-amber-800',
  'waiting attend': 'bg-sky-100 text-sky-800',
  Attended: 'bg-emerald-100 text-emerald-800',
  Cancelled: 'bg-red-100 text-red-700',
  'لم يحضر': 'bg-zinc-200 text-zinc-700',
}[props.status] || 'bg-zinc-100 text-zinc-700'))
</script>
