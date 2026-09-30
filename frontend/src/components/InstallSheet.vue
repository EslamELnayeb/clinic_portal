<template>
  <Modal :open="pwa.state.sheet" :title="t(`inst.${key}.title`)" @close="pwa.state.sheet = false">
    <p v-if="pwa.platform === 'ios' && !pwa.isIOSSafari" class="mb-4 flex items-center gap-2 rounded-2xl bg-amber-50 p-3 text-sm font-medium text-amber-800">
      <Icon name="info" class="shrink-0" /> {{ t('ios_open_safari') }}
    </p>
    <p v-if="key === 'unsupported'" class="text-muted">{{ t('inst.unsupported.text') }}</p>
    <ol v-else class="space-y-3">
      <li v-for="(s, i) in steps" :key="i" class="flex items-center gap-4 rounded-2xl border border-line bg-canvas p-4">
        <span class="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-cta font-lat text-sm font-bold text-white">{{ i + 1 }}</span>
        <span class="min-w-0 flex-1">
          <span class="block font-bold">{{ s.title }}</span>
          <span v-if="s.hint" class="block text-sm text-muted">{{ s.hint }}</span>
        </span>
        <span class="grid h-11 w-11 shrink-0 place-items-center rounded-xl border border-line bg-surface text-brand-600"><Icon :name="s.icon" :size="22" /></span>
      </li>
    </ol>
    <template #actions>
      <UiButton block variant="secondary" @click="pwa.state.sheet = false">{{ t('got_it') }}</UiButton>
    </template>
  </Modal>
</template>

<script setup>
import { computed } from 'vue'
import { usePwa } from '@/composables/usePwa'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'
import Modal from './ui/Modal.vue'
import UiButton from './ui/UiButton.vue'

const pwa = usePwa()
const key = computed(() => pwa.platform)
const ICONS = {
  ios: ['share', 'plus-square', 'check'],
  android: ['more-vertical', 'download', 'check'],
  samsung: ['menu', 'plus-square', 'check'],
  'android-firefox': ['more-vertical', 'download', 'check'],
  desktop: ['monitor', 'download', 'check'],
  'mac-safari': ['share', 'plus-square', 'check'],
}
const steps = computed(() =>
  (ICONS[key.value] || []).map((icon, i) => ({ icon, title: t(`inst.${key.value}.s${i + 1}`), hint: t(`inst.${key.value}.h${i + 1}`) })),
)
</script>
