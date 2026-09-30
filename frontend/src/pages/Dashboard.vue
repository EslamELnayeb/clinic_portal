<template>
  <div class="space-y-6">
    <!-- Greeting -->
    <section class="animate-rise pt-2">
      <span class="badge-pill">{{ todayLabel }}</span>
      <h1 class="mt-3 text-3xl font-extrabold leading-tight sm:text-4xl">
        {{ t('hello', '') }}<span class="grad-text">{{ session.firstName }}</span>
      </h1>
      <p class="mt-1.5 text-muted">{{ t('home_sub') }}</p>
    </section>

    <div v-if="session.profileMissing.length" class="card flex flex-col gap-3 border-amber-200 bg-amber-50/90 p-4 sm:flex-row sm:items-center">
      <span class="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-amber-100 text-amber-700"><Icon name="file" /></span>
      <div class="flex-1">
        <p class="font-bold text-amber-900">{{ t('complete_profile_title') }}</p>
        <p class="text-sm text-amber-800">{{ t('complete_profile_text') }}</p>
      </div>
      <UiButton size="sm" to="/profile">{{ t('complete_now') }}</UiButton>
    </div>

    <div class="grid gap-4 lg:grid-cols-[1.35fr_1fr]">
      <!-- Next appointment -->
      <section :aria-label="t('next_appointment')">
        <div v-if="loading" class="h-60 animate-pulse rounded-[30px] bg-line/60" aria-busy="true"></div>
        <ErrorState v-else-if="error" class="card" :error="error" @retry="load" />
        <article v-else-if="next" class="relative h-full overflow-hidden rounded-[30px] bg-grad-deep p-6 text-white shadow-lift sm:p-7">
          <div aria-hidden="true" class="absolute -end-16 -top-20 h-56 w-56 rounded-full bg-white/15 blur-sm"></div>
          <div aria-hidden="true" class="absolute -bottom-24 start-1/3 h-56 w-56 rounded-full bg-[#E2C2DC]/30 blur-2xl"></div>
          <div class="relative flex items-center justify-between gap-3">
            <p class="text-sm font-bold text-white/85">{{ t('next_appointment') }}</p>
            <span class="rounded-full bg-white/20 px-3 py-1 text-xs font-bold backdrop-blur">{{ countdown }}</span>
          </div>
          <div class="relative mt-5 flex items-center gap-5">
            <div class="grid w-[5.5rem] shrink-0 place-items-center rounded-3xl border border-white/30 bg-white/15 py-3 backdrop-blur">
              <span class="text-xs font-medium">{{ fmtDayParts(next.appointment_date).weekday }}</span>
              <span class="font-lat text-4xl font-bold tabular-nums">{{ fmtDayParts(next.appointment_date).day }}</span>
              <span class="text-xs font-medium">{{ fmtDayParts(next.appointment_date).month }}</span>
            </div>
            <div class="min-w-0">
              <p class="font-lat text-3xl font-bold tabular-nums" dir="ltr">{{ fmtTime(next.appointment_time) }}</p>
              <p class="mt-1.5 truncate text-lg font-bold">{{ lang === 'ar' ? next.doctor_display_ar : next.doctor_display_en }}</p>
              <p class="truncate text-sm text-white/85">{{ next.service_name }}</p>
            </div>
          </div>
          <!-- ticket perforation -->
          <div class="relative my-5 border-t-2 border-dashed border-white/25" aria-hidden="true"></div>
          <div class="relative flex flex-wrap gap-2">
            <UiButton variant="light" size="sm" to="/appointments" icon="calendar">{{ t('view_all') }}</UiButton>
            <UiButton v-if="clinic.maps_url" variant="light" size="sm" :href="clinic.maps_url" icon="map-pin" target="_blank" rel="noopener">{{ t('open_maps') }}</UiButton>
          </div>
        </article>
        <div v-else class="card relative h-full overflow-hidden rounded-[30px] bg-hero p-6 sm:p-7">
          <div aria-hidden="true" class="absolute -end-10 -top-10 h-40 w-40 rounded-full bg-deco-2 blur-2xl"></div>
          <span class="relative grid h-14 w-14 place-items-center rounded-2xl bg-surface text-brand-600 shadow-soft"><Icon name="calendar-plus" :size="26" /></span>
          <h2 class="relative mt-5 text-2xl font-extrabold">{{ t('book_cta_title') }}</h2>
          <p class="relative mt-1.5 max-w-sm text-muted">{{ t('no_next_sub') }}</p>
          <UiButton class="relative mt-6" icon="calendar-plus" to="/book">{{ t('book_now') }}</UiButton>
        </div>
      </section>

      <!-- Book CTA / contact -->
      <section class="card flex flex-col rounded-[30px] p-6">
        <template v-if="next">
          <span class="grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-600"><Icon name="calendar-plus" /></span>
          <h2 class="mt-4 text-xl font-extrabold">{{ t('book_cta_title') }}</h2>
          <p class="mt-1 text-sm leading-relaxed text-muted">{{ t('book_cta_text') }}</p>
          <UiButton class="mt-5 self-start" icon="arrow-up-left" to="/book">{{ t('book_now') }}</UiButton>
        </template>
        <template v-else>
          <p class="text-sm font-bold text-muted">{{ t('contact_sub') }}</p>
          <h2 class="mt-1 text-xl font-extrabold">{{ t('contact_title') }}</h2>
          <ul class="mt-4 space-y-3 text-sm">
            <li v-if="clinic.hours" class="flex items-start gap-3"><Icon name="clock" :size="18" class="mt-0.5 shrink-0 text-brand-600" />{{ clinic.hours }}</li>
            <li v-if="clinic.address" class="flex items-start gap-3"><Icon name="map-pin" :size="18" class="mt-0.5 shrink-0 text-brand-600" />{{ clinic.address }}</li>
          </ul>
          <div class="mt-auto flex flex-wrap gap-2 pt-5"><ContactButtons /></div>
        </template>
      </section>
    </div>

    <!-- Quick actions -->
    <section>
      <h2 class="mb-3 text-sm font-bold text-muted">{{ t('quick_actions') }}</h2>
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <component :is="a.href ? 'a' : RouterLink" v-for="a in actions" :key="a.label" v-bind="a.href ? { href: a.href } : { to: a.to }"
          class="card group relative flex min-h-[124px] flex-col justify-between overflow-hidden p-4 transition duration-300 hover:-translate-y-1 hover:border-brand-100 hover:shadow-lift">
          <span aria-hidden="true" class="absolute -end-8 -top-8 h-24 w-24 rounded-full opacity-0 blur-xl transition duration-500 group-hover:opacity-60" :class="a.glow"></span>
          <span class="relative grid h-12 w-12 place-items-center rounded-2xl transition duration-300 group-hover:scale-105" :class="a.tone"><Icon :name="a.icon" /></span>
          <span class="relative flex items-center justify-between gap-2 font-bold">{{ t(a.label) }}
            <Icon name="arrow-up-left" :size="16" class="text-muted transition group-hover:text-brand-600" />
          </span>
        </component>
      </div>
    </section>

    <!-- Clinic contact (when the side card is used for booking) -->
    <section v-if="next && (clinic.phone || clinic.whatsapp)" class="card flex flex-col gap-4 rounded-[30px] p-5 sm:flex-row sm:items-center">
      <span class="grid h-14 w-14 shrink-0 place-items-center rounded-2xl border border-line bg-surface shadow-soft"><img :src="logo" alt="" class="h-9 w-auto" /></span>
      <div class="min-w-0 flex-1">
        <p class="font-bold">{{ t('contact_title') }}</p>
        <p v-if="clinic.hours" class="flex items-center gap-1.5 text-sm text-muted"><Icon name="clock" :size="15" />{{ clinic.hours }}</p>
      </div>
      <div class="flex flex-wrap gap-2"><ContactButtons /></div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { call, getBoot } from '@/api'
import { useSession } from '@/stores/session'
import { lang, t } from '@/i18n'
import { fmtDate, fmtDayParts, fmtTime, todayISO } from '@/format'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import ContactButtons from '@/components/ui/ContactButtons.vue'

const session = useSession()
const loading = ref(true)
const error = ref(null)
const next = ref(null)
const clinic = getBoot()?.clinic || {}
const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
const todayLabel = computed(() => fmtDate(todayISO()))

const countdown = computed(() => {
  if (!next.value) return ''
  const days = Math.round((new Date(next.value.appointment_date) - new Date(todayISO())) / 864e5)
  return days <= 0 ? t('when_today') : days === 1 ? t('when_tomorrow') : t('when_in_days', days)
})

const actions = computed(() => [
  { label: 'qa_book', to: '/book', icon: 'calendar-plus', tone: 'bg-cta text-white', glow: 'bg-brand-500' },
  { label: 'qa_appointments', to: '/appointments', icon: 'calendar', tone: 'bg-brand-50 text-brand-700', glow: 'bg-brand-500' },
  { label: 'qa_profile', to: '/profile', icon: 'user', tone: 'bg-accent-400/35 text-accent-500', glow: 'bg-accent-400' },
  ...(clinic.phone ? [{ label: 'qa_call', href: `tel:${clinic.phone}`, icon: 'phone', tone: 'bg-emerald-50 text-emerald-700', glow: 'bg-emerald-300' }] : []),
])

async function load() {
  loading.value = true
  error.value = null
  try {
    const rows = await call('patient.get_appointments', { scope: 'upcoming' })
    next.value = rows[0] || null
  } catch (e) {
    error.value = e
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>
