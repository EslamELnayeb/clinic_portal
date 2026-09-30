<template>
  <nav :aria-label="label">
    <!-- Mobile: compact progress; desktop: labelled steps -->
    <div class="sm:hidden">
      <div class="flex items-center justify-between text-sm">
        <span class="font-bold text-brand-700">{{ steps[current] }}</span>
        <span class="text-muted tabular-nums">{{ current + 1 }} / {{ steps.length }}</span>
      </div>
      <div class="mt-2 h-1.5 overflow-hidden rounded-full bg-line" role="progressbar" :aria-valuenow="current + 1" aria-valuemin="1" :aria-valuemax="steps.length">
        <div class="h-full rounded-full bg-grad transition-all duration-500" :style="{ width: `${((current + 1) / steps.length) * 100}%` }"></div>
      </div>
    </div>
    <ol class="hidden items-center gap-2 sm:flex">
      <li v-for="(s, i) in steps" :key="s" class="flex flex-1 items-center gap-2 last:flex-none">
        <button type="button" class="flex items-center gap-2 rounded-full py-1 pe-3 text-sm font-bold transition disabled:cursor-default"
          :class="i === current ? 'text-brand-700' : i < current ? 'text-ink hover:text-brand-700' : 'text-muted'"
          :disabled="i >= current || !clickable" :aria-current="i === current ? 'step' : undefined" @click="$emit('go', i)">
          <span class="grid h-8 w-8 place-items-center rounded-full text-sm transition"
            :class="i === current ? 'bg-cta text-white shadow-md' : i < current ? 'bg-grad text-white' : 'border-2 border-line bg-surface'">
            <Icon v-if="i < current" name="check" :size="16" :stroke="3" /><template v-else>{{ i + 1 }}</template>
          </span>
          <span class="whitespace-nowrap">{{ s }}</span>
        </button>
        <span v-if="i < steps.length - 1" class="h-0.5 flex-1 rounded-full" :class="i < current ? 'bg-brand-300 bg-brand-500/40' : 'bg-line'" aria-hidden="true"></span>
      </li>
    </ol>
  </nav>
</template>

<script setup>
import Icon from './Icon.vue'
defineProps({ steps: Array, current: Number, label: String, clickable: { type: Boolean, default: true } })
defineEmits(['go'])
</script>
