<template>
  <StateBlock tone="error" :icon="error?.kind === 'network' ? 'wifi-off' : 'alert'" :title="t('err.load_title')" :text="errorText(error)">
    <UiButton icon="refresh" @click="$emit('retry')">{{ t('retry') }}</UiButton>
    <ContactButtons v-if="error?.kind === 'server'" compact />
  </StateBlock>
</template>

<script setup>
import { errorText, t } from '@/i18n'
import StateBlock from './StateBlock.vue'
import UiButton from './UiButton.vue'
import ContactButtons from './ContactButtons.vue'
defineProps({ error: Object })
defineEmits(['retry'])
</script>
