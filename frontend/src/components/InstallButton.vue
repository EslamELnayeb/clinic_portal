<template>
  <button v-if="pwa.canInstall.value" type="button"
    class="btn min-h-[44px] gap-2 border border-brand-100 bg-brand-50/80 px-3 text-sm text-brand-700 hover:border-brand-500 hover:bg-brand-50 sm:px-4"
    :aria-label="t('install_btn')" @click="install">
    <Icon name="download" :size="18" /><span :class="compact ? 'sr-only' : 'hidden sm:inline'">{{ t('install_short') }}</span>
  </button>
</template>

<script setup>
import { usePwa } from '@/composables/usePwa'
import { useToast } from '@/stores/toast'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'

defineProps({ compact: Boolean })
const pwa = usePwa()
const toast = useToast()
async function install() {
  if ((await pwa.install()) === 'accepted') toast.success(t('installed_ok'))
}
</script>
