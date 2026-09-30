<template>
  <div class="flex flex-col gap-4 sm:flex-row sm:items-center">
    <div class="flex min-w-0 flex-1 items-center gap-4">
      <span class="grid h-14 w-14 shrink-0 place-items-center rounded-2xl border border-line bg-surface shadow-soft">
        <img :src="logo" alt="" class="h-9 w-auto" />
      </span>
      <div class="min-w-0 flex-1">
        <p class="font-bold">{{ pwa.canInstall.value ? t('install_title') : t('installed_title') }}</p>
        <p class="text-sm text-muted">{{ pwa.canInstall.value ? t('install_text') : t('installed_text') }}</p>
      </div>
    </div>
    <UiButton v-if="pwa.canInstall.value" icon="download" class="shrink-0" @click="install">{{ t('install_btn') }}</UiButton>
    <span v-else class="chip shrink-0 gap-1.5 bg-emerald-100 px-3 py-1.5 text-sm text-emerald-800"><Icon name="check" :size="16" />{{ t('installed_chip') }}</span>
  </div>
</template>

<script setup>
import { usePwa } from '@/composables/usePwa'
import { useToast } from '@/stores/toast'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'
import UiButton from './ui/UiButton.vue'

const pwa = usePwa()
const toast = useToast()
const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
async function install() {
  if ((await pwa.install()) === 'accepted') toast.success(t('installed_ok'))
}
</script>
