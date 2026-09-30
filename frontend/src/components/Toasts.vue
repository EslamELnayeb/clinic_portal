<template>
  <div class="pointer-events-none fixed inset-x-0 top-[calc(env(safe-area-inset-top)+5rem)] z-[60] flex flex-col items-center gap-2 px-4" aria-live="polite">
    <TransitionGroup name="toast">
      <div v-for="item in toast.items" :key="item.id" :role="item.kind === 'error' ? 'alert' : 'status'"
        class="pointer-events-auto flex w-full max-w-md items-start gap-3 rounded-2xl px-4 py-3 text-sm font-medium shadow-xl"
        :class="{ 'bg-red-600 text-white': item.kind === 'error', 'bg-emerald-600 text-white': item.kind === 'success', 'bg-ink text-white': item.kind === 'info' }">
        <Icon :name="item.kind === 'error' ? 'alert' : item.kind === 'success' ? 'check-circle' : 'info'" class="mt-0.5" />
        <span class="flex-1 leading-relaxed">{{ item.text }}</span>
        <button class="-m-1 grid h-8 w-8 place-items-center rounded-full opacity-80 hover:bg-white/15 hover:opacity-100" :aria-label="t('close')" @click="toast.remove(item.id)">
          <Icon name="x" :size="16" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<script setup>
import { useToast } from '@/stores/toast'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'
const toast = useToast()
</script>

<style>
.toast-enter-active, .toast-leave-active { transition: all .22s ease; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-10px) scale(.98); }
</style>
