<template>
  <template v-if="clinic.phone || clinic.whatsapp">
    <UiButton v-if="clinic.phone" variant="secondary" icon="phone" :href="`tel:${clinic.phone}`" :size="compact ? 'md' : 'md'">
      {{ t('call_us') }}
    </UiButton>
    <UiButton v-if="clinic.whatsapp" variant="secondary" icon="message" :href="`https://wa.me/${clinic.whatsapp}`" target="_blank" rel="noopener">
      {{ t('whatsapp_us') }}
    </UiButton>
  </template>
</template>

<script setup>
import { getBoot } from '@/api'
import { t } from '@/i18n'
import UiButton from './UiButton.vue'
defineProps({ compact: Boolean })
const clinic = getBoot()?.clinic || {}
</script>
