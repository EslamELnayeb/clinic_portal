<template>
  <button v-if="theme.available" type="button" class="btn glass min-h-[44px] w-11 !px-0 text-ink/80 hover:text-brand-700"
    :aria-label="dark ? t('theme_to_light') : t('theme_to_dark')" :aria-pressed="dark" :title="dark ? t('theme_to_light') : t('theme_to_dark')"
    @click="theme.toggle()">
    <Transition name="spin" mode="out-in">
      <Icon :key="dark ? 'sun' : 'moon'" :name="dark ? 'sun' : 'moon'" :size="19" />
    </Transition>
  </button>
</template>

<script setup>
import { computed } from 'vue'
import { useTheme } from '@/composables/useTheme'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'

const theme = useTheme()
const dark = computed(() => theme.state.theme === 'dark')
</script>

<style>
.spin-enter-active, .spin-leave-active { transition: transform .25s ease, opacity .2s ease; }
.spin-enter-from { transform: rotate(-90deg) scale(.6); opacity: 0; }
.spin-leave-to { transform: rotate(90deg) scale(.6); opacity: 0; }
</style>
