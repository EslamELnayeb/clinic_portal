<template>
  <div v-if="theme.available">
    <div class="seg !grid w-full grid-cols-3" role="radiogroup" :aria-label="t('appearance')">
      <button v-for="o in options" :key="o.mode" type="button" role="radio" :aria-checked="theme.state.mode === o.mode"
        :aria-selected="theme.state.mode === o.mode" class="!flex items-center justify-center gap-1.5 !px-2" @click="theme.set(o.mode)">
        <Icon :name="o.icon" :size="17" />{{ t(o.label) }}
      </button>
    </div>
    <p class="mt-2 text-sm text-muted">{{ t('appearance_hint') }}</p>
  </div>
</template>

<script setup>
import { useTheme } from '@/composables/useTheme'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'

const theme = useTheme()
const options = [
  { mode: 'light', icon: 'sun', label: 'theme_light' },
  { mode: 'dark', icon: 'moon', label: 'theme_dark' },
  { mode: 'system', icon: 'contrast', label: 'theme_system' },
]
</script>
