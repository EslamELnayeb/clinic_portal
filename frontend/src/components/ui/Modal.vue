<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="open" class="fixed inset-0 z-50 flex items-end justify-center bg-[#0A1B2E]/45 backdrop-blur-sm sm:items-center sm:p-4"
        @click.self="$emit('close')">
        <div ref="panel" :role="alert ? 'alertdialog' : 'dialog'" aria-modal="true" :aria-labelledby="titleId" tabindex="-1"
          class="modal-panel max-h-[92vh] w-full overflow-y-auto rounded-t-[30px] bg-surface p-6 pb-[calc(1.5rem+env(safe-area-inset-bottom))] shadow-2xl outline-none sm:max-w-md sm:rounded-[28px]"
          @keydown.esc="$emit('close')" @keydown.tab="trap">
          <div class="mx-auto mb-4 h-1.5 w-10 rounded-full bg-line sm:hidden" aria-hidden="true"></div>
          <div class="flex items-start gap-3">
            <h2 :id="titleId" class="flex-1 text-lg font-bold">{{ title }}</h2>
            <button class="-m-2 grid h-11 w-11 place-items-center rounded-full text-muted hover:bg-canvas" :aria-label="t('close')" @click="$emit('close')">
              <Icon name="x" />
            </button>
          </div>
          <div class="mt-2"><slot /></div>
          <div v-if="$slots.actions" class="mt-6 flex flex-col-reverse gap-2 sm:flex-row"><slot name="actions" /></div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { nextTick, ref, watch } from 'vue'
import { t } from '@/i18n'
import Icon from './Icon.vue'

const props = defineProps({ open: Boolean, title: String, alert: Boolean })
defineEmits(['close'])
const panel = ref(null)
const titleId = `m-${Math.random().toString(36).slice(2, 8)}`
let lastFocus = null
watch(() => props.open, (v) => {
  if (v) {
    lastFocus = document.activeElement
    document.body.style.overflow = 'hidden'
    nextTick(() => panel.value?.focus())
  } else {
    document.body.style.overflow = ''
    lastFocus?.focus?.()
  }
})
function trap(e) {
  const f = panel.value?.querySelectorAll('a[href],button:not([disabled]),input,select,textarea,[tabindex]:not([tabindex="-1"])')
  if (!f?.length) return
  const first = f[0], last = f[f.length - 1]
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
}
</script>

<style>
.modal-enter-active, .modal-leave-active { transition: opacity .2s ease; }
.modal-enter-active .modal-panel, .modal-leave-active .modal-panel { transition: transform .25s cubic-bezier(.2,.8,.2,1); }
.modal-enter-from, .modal-leave-to { opacity: 0; }
.modal-enter-from .modal-panel, .modal-leave-to .modal-panel { transform: translateY(24px); }
</style>
