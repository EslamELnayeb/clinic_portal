<template>
  <a href="#main" class="sr-only focus:not-sr-only focus:fixed focus:start-3 focus:top-3 focus:z-[70] btn bg-cta px-4 text-white">
    {{ lang === 'ar' ? 'تخطَّ إلى المحتوى' : 'Skip to content' }}
  </a>
  <div class="mesh" aria-hidden="true"><i></i><i></i><i></i></div>

  <!-- ===== Auth layout: login / register ===== -->
  <div v-if="layout === 'auth'" class="min-h-screen lg:grid lg:grid-cols-[1.05fr_1fr] lg:gap-6 lg:p-6">
    <!-- Brand panel (desktop) — same visual language as the public website hero -->
    <aside class="relative hidden overflow-hidden rounded-[34px] border border-line bg-hero p-12 lg:flex lg:flex-col">
      <div aria-hidden="true" class="orb start-[-10%] top-[30%] h-80 w-80 bg-deco-1"></div>
      <div aria-hidden="true" class="orb orb-slow end-[-8%] top-[-12%] h-72 w-72 bg-deco-2"></div>
      <a href="/" class="relative flex w-fit items-center gap-3 rounded-full border border-line bg-surface/80 py-1.5 pe-5 ps-2 backdrop-blur">
        <img :src="logo" alt="" class="h-9 w-auto" />
        <span><b class="block font-extrabold leading-tight">{{ clinicName }}</b><small class="block font-lat text-[11px] text-muted" dir="ltr">2Care Medical Complex</small></span>
      </a>

      <div class="relative my-auto grid place-items-center py-10" aria-hidden="true">
        <div class="absolute h-80 w-80 rounded-full border border-dashed border-brand-500/30 motion-safe:animate-[spin_80s_linear_infinite]"></div>
        <div class="absolute h-56 w-56 rounded-full border border-accent-400/70"></div>
        <div class="absolute h-72 w-72 rounded-full bg-[radial-gradient(circle,rgba(137,212,237,.5),rgba(226,194,220,.28)_55%,transparent_72%)]"></div>
        <svg viewBox="0 0 190 220" class="relative w-40 drop-shadow-[0_30px_40px_rgba(53,123,189,.25)] motion-safe:animate-[bob_7s_ease-in-out_infinite]">
          <defs>
            <linearGradient id="atf" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" /><stop offset=".55" stop-color="#E8F5FC" /><stop offset="1" stop-color="#F4E6F1" /></linearGradient>
            <linearGradient id="ats" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#357BBD" /><stop offset=".6" stop-color="#89D4ED" /><stop offset="1" stop-color="#C99BC1" /></linearGradient>
          </defs>
          <path d="M95 40c-17-14-34-20-51-16-28 7-38 36-30 64 5 19 12 35 15 56 3 23 8 50 23 50 17 0 17-38 23-53 4-10 12-13 20-13s16 3 20 13c6 15 6 53 23 53 15 0 20-27 23-50 3-21 10-37 15-56 8-28-2-57-30-64-17-4-34 2-51 16z" fill="url(#atf)" stroke="url(#ats)" stroke-width="3" stroke-linejoin="round" />
          <path d="M52 62c11 6 24 9 36 9" stroke="#fff" stroke-width="6" stroke-linecap="round" fill="none" opacity=".9" />
        </svg>
      </div>

      <div class="relative max-w-lg">
        <h2 class="text-5xl font-extrabold leading-[1.2]">{{ t('auth_h1') }}<br /><span class="grad-text">{{ t('auth_h2') }}</span></h2>
        <p class="mt-4 text-lg leading-relaxed text-ink/75">{{ t('auth_sub') }}</p>
        <ul class="mt-7 flex flex-wrap gap-2">
          <li v-for="f in features" :key="f.icon" class="flex items-center gap-2 rounded-full border border-line bg-surface/75 px-3.5 py-2 text-sm font-bold shadow-soft backdrop-blur">
            <Icon :name="f.icon" :size="17" class="text-brand-600" />{{ f.text }}
          </li>
        </ul>
      </div>
    </aside>

    <div class="flex min-h-screen flex-col lg:min-h-0">
      <header class="flex items-center gap-2 px-4 pt-[max(1rem,env(safe-area-inset-top))] sm:px-8 lg:px-2 lg:pt-2">
        <a href="/" class="glass flex min-w-0 items-center gap-2.5 rounded-full py-1.5 pe-4 ps-2 lg:invisible">
          <img :src="logo" alt="" class="h-8 w-auto shrink-0" /><b class="truncate text-[15px] font-extrabold">{{ clinicName }}</b>
        </a>
        <div class="ms-auto flex shrink-0 items-center gap-1.5">
          <InstallButton compact />
          <ThemeToggle />
          <button class="btn glass min-h-[44px] px-3 text-sm text-ink/80 hover:text-brand-700" :aria-label="t('language')" @click="toggleLang">
            <Icon name="globe" :size="18" /><span class="hidden sm:inline">{{ t('language') }}</span>
          </button>
        </div>
      </header>
      <main id="main" class="flex flex-1 items-start justify-center px-4 pt-6 transition-[padding] sm:items-center sm:px-8"
        :class="pwa.showBanner.value ? 'pb-28' : 'pb-10'">
        <RouterView v-slot="{ Component }">
          <Transition name="page" mode="out-in"><component :is="Component" /></Transition>
        </RouterView>
      </main>
    </div>
  </div>

  <!-- ===== App layout ===== -->
  <div v-else-if="layout === 'app'" class="min-h-screen">
    <header class="sticky top-0 z-30 pt-[env(safe-area-inset-top)]">
      <div class="mx-auto flex max-w-6xl items-center gap-2 px-3 py-3 sm:px-5">
        <RouterLink to="/" class="glass flex min-w-0 items-center gap-2.5 rounded-full py-1.5 pe-4 ps-2">
          <img :src="logo" alt="" class="h-8 w-auto" />
          <span class="min-w-0 leading-tight">
            <b class="block truncate text-[15px] font-extrabold">{{ clinicName }}</b>
            <small class="block truncate text-[11px] font-bold text-muted">{{ t('portal') }}</small>
          </span>
        </RouterLink>
        <nav class="glass mx-auto hidden items-center gap-0.5 rounded-full p-1 md:flex" :aria-label="t('portal')">
          <RouterLink v-for="item in nav" :key="item.to" :to="item.to" v-slot="{ href, navigate, isActive, isExactActive }" custom>
            <a :href="href" class="flex min-h-[40px] items-center gap-2 rounded-full px-4 text-sm font-bold transition"
              :class="isOn(item, isActive, isExactActive) ? 'bg-cta text-white shadow-md' : 'text-ink/70 hover:bg-canvas hover:text-ink'"
              :aria-current="isOn(item, isActive, isExactActive) ? 'page' : undefined" @click="navigate">
              <Icon :name="item.icon" :size="17" />{{ t(item.label) }}
            </a>
          </RouterLink>
        </nav>
        <div class="ms-auto flex items-center gap-1.5 md:ms-0">
          <InstallButton />
          <ThemeToggle />
          <button class="btn glass min-h-[44px] px-3 text-sm text-ink/80 hover:text-brand-700" :aria-label="t('language')" @click="toggleLang">
            <Icon name="globe" :size="18" /><span class="hidden lg:inline">{{ t('language') }}</span>
          </button>
          <button class="btn glass hidden min-h-[44px] px-3 text-sm text-ink/80 hover:text-red-700 md:inline-flex" :aria-label="t('logout')" @click="session.logout()">
            <Icon name="logout" :size="18" /><span class="hidden lg:inline">{{ t('logout') }}</span>
          </button>
        </div>
      </div>
    </header>

    <main id="main" class="mx-auto max-w-5xl px-4 pt-3 md:pt-6"
      :class="pwa.showBanner.value ? 'pb-[calc(12rem+env(safe-area-inset-bottom))] md:pb-28' : 'pb-[calc(7rem+env(safe-area-inset-bottom))] md:pb-14'">
      <RouterView v-slot="{ Component, route }">
        <Transition name="page" mode="out-in"><component :is="Component" :key="route.name" /></Transition>
      </RouterView>
    </main>

    <!-- Mobile: floating tab bar -->
    <nav class="fixed inset-x-3 bottom-[calc(.75rem+env(safe-area-inset-bottom))] z-30 md:hidden" :aria-label="t('portal')">
      <div class="glass mx-auto grid max-w-md rounded-full p-1.5 shadow-lift" :style="{ gridTemplateColumns: `repeat(${nav.length}, 1fr)` }">
        <RouterLink v-for="item in nav" :key="item.to" :to="item.to" v-slot="{ href, navigate, isActive, isExactActive }" custom>
          <a :href="href" class="flex min-h-[54px] flex-col items-center justify-center gap-0.5 rounded-full text-[11px] font-bold transition"
            :class="isOn(item, isActive, isExactActive) ? 'bg-cta text-white shadow-md' : 'text-ink/60'"
            :aria-current="isOn(item, isActive, isExactActive) ? 'page' : undefined" @click="navigate">
            <Icon :name="item.icon" :size="21" />
            <span class="max-w-full truncate px-1">{{ t(item.short || item.label) }}</span>
          </a>
        </RouterLink>
      </div>
    </nav>
  </div>

  <!-- First paint while the router resolves the session -->
  <div v-else class="grid min-h-screen place-items-center" aria-busy="true">
    <img :src="logo" alt="" class="h-16 w-auto animate-pulse" />
  </div>

  <Toasts />
  <InstallBanner v-if="layout" :with-tab-bar="layout === 'app'" />
  <InstallSheet />
  <ConsentBanner />
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useToast } from '@/stores/toast'
import { getBoot } from '@/api'
import { useSession } from '@/stores/session'
import { lang, t, toggleLang } from '@/i18n'
import Icon from '@/components/ui/Icon.vue'
import Toasts from '@/components/Toasts.vue'
import InstallBanner from '@/components/InstallBanner.vue'
import InstallButton from '@/components/InstallButton.vue'
import InstallSheet from '@/components/InstallSheet.vue'
import ConsentBanner from '@/components/ConsentBanner.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { usePwa } from '@/composables/usePwa'

const route = useRoute()
const router = useRouter()
const session = useSession()
const toast = useToast()
const pwa = usePwa()

// Session expired while using the app → back to login, then return here.
function onAuthRequired() {
  if (route.meta.guest) return
  session.apply(null)
  toast.show(t('err.auth'), 'info', 6000)
  router.replace({ name: 'login', query: { redirect: route.fullPath } })
}
onMounted(() => window.addEventListener('portal:auth-required', onAuthRequired))
onBeforeUnmount(() => window.removeEventListener('portal:auth-required', onAuthRequired))
const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
const clinicName = getBoot()?.clinic?.name || 'مجمع توكير الطبي'
const layout = computed(() => (!route.matched.length ? null : route.meta.layout || 'app'))
const isOn = (item, isActive, isExactActive) => (item.to === '/' ? isExactActive : isActive)
const nav = computed(() => {
  if (session.isDoctor && !session.isPatient) return [{ to: '/doctor/today', label: 'nav.doctor', icon: 'stethoscope' }]
  const items = [
    { to: '/', label: 'nav.home', icon: 'home' },
    { to: '/book', label: 'nav.book', icon: 'calendar-plus' },
    { to: '/appointments', label: 'nav.appointments', icon: 'calendar' },
    { to: '/profile', label: 'nav.profile', icon: 'user' },
  ]
  if (session.isDoctor) items.push({ to: '/doctor/today', label: 'nav.doctor', icon: 'stethoscope' })
  return items
})
const features = computed(() =>
  lang.value === 'ar'
    ? [{ icon: 'calendar-plus', text: 'احجز في أقل من دقيقة' }, { icon: 'clock', text: 'أوقات حقيقية من جدول الطبيب' }, { icon: 'refresh', text: 'عدّل أو ألغِ بسهولة' }, { icon: 'shield', text: 'بياناتك محمية' }]
    : [{ icon: 'calendar-plus', text: 'Book in under a minute' }, { icon: 'clock', text: "Real times from the doctor's schedule" }, { icon: 'refresh', text: 'Reschedule or cancel easily' }, { icon: 'shield', text: 'Your data is protected' }],
)
</script>

<style>
.page-enter-active, .page-leave-active { transition: opacity .18s ease, transform .22s cubic-bezier(.16, 1, .3, 1); }
.page-enter-from { opacity: 0; transform: translateY(8px); }
.page-leave-to { opacity: 0; }
.orb { position: absolute; border-radius: 9999px; filter: blur(50px); opacity: .7; animation: orbFloat 16s ease-in-out infinite alternate; }
.orb-slow { animation-duration: 22s; }
@keyframes orbFloat { 50% { transform: translate3d(6%, -5%, 0) scale(1.08); } }
@keyframes bob { 50% { transform: translateY(-10px); } }
</style>
