<template>
  <Transition name="install">
    <aside v-if="visible" class="fixed inset-x-3 z-40 mx-auto max-w-md sm:inset-x-auto sm:end-6 sm:mx-0 sm:w-[26rem]"
      :class="bottomClass" role="dialog" aria-labelledby="install-title" aria-describedby="install-text">
      <div class="glass relative flex items-center gap-3 overflow-hidden rounded-[22px] p-2.5 pe-2 shadow-lift">
        <div aria-hidden="true" class="absolute -end-8 -top-10 h-24 w-24 rounded-full bg-grad opacity-20 blur-2xl"></div>
        <span class="relative grid h-12 w-12 shrink-0 place-items-center rounded-2xl border border-line bg-surface shadow-soft">
          <img :src="logo" alt="" class="h-8 w-auto" />
        </span>
        <div class="relative min-w-0 flex-1">
          <p id="install-title" class="truncate text-sm font-extrabold leading-snug">{{ t('install_title') }}</p>
          <p id="install-text" class="line-clamp-2 text-xs leading-snug text-muted">{{ t('install_note') }}</p>
        </div>
        <UiButton size="sm" icon="download" class="relative shrink-0 !bg-cta !text-white hover:!bg-cta-hover" :loading="busy" @click="install">{{ t('install_cta') }}</UiButton>
        <button class="relative grid h-9 w-9 shrink-0 place-items-center rounded-full text-muted transition hover:bg-canvas hover:text-ink"
          :aria-label="t('install_close')" @click="pwa.closeBanner()">
          <Icon name="x" :size="17" />
        </button>
      </div>
    </aside>
  </Transition>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { usePwa } from '@/composables/usePwa'
import { useToast } from '@/stores/toast'
import { t } from '@/i18n'
import Icon from './ui/Icon.vue'
import UiButton from './ui/UiButton.vue'

// Shown on every page load (after a short pause so it never covers first paint) until the app is
// installed. Closing it hides it for this visit only; a reload brings it back.
const props = defineProps({ withTabBar: Boolean })
const pwa = usePwa()
const toast = useToast()
const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
const ready = ref(false)
const busy = ref(false)
onMounted(() => setTimeout(() => (ready.value = true), 1200))
const visible = computed(() => ready.value && pwa.showBanner.value && !pwa.state.sheet)
const bottomClass = computed(() => (props.withTabBar ? 'bottom-[calc(5.5rem+env(safe-area-inset-bottom))] md:bottom-6' : 'bottom-[calc(1rem+env(safe-area-inset-bottom))]'))

async function install() {
  busy.value = true
  const outcome = await pwa.install().finally(() => (busy.value = false))
  if (outcome === 'accepted') toast.success(t('installed_ok'))
}
</script>

<style>
.install-enter-active { transition: opacity .35s ease, transform .5s cubic-bezier(.16, 1, .3, 1); }
.install-leave-active { transition: opacity .2s ease, transform .25s ease; }
.install-enter-from { opacity: 0; transform: translateY(24px) scale(.98); }
.install-leave-to { opacity: 0; transform: translateY(12px); }
</style>
