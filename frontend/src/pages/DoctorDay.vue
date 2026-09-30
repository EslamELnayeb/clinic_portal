<template>
  <section>
    <div class="flex flex-wrap items-center gap-3">
      <div class="me-auto">
        <h1 class="text-3xl font-extrabold"><span class="grad-text">{{ t('doctor_day') }}</span></h1>
        <p class="text-muted">{{ data?.doctor_name }} · {{ t('appointments_count', active.length) }}</p>
      </div>
      <span v-if="connected" class="chip gap-1.5 bg-emerald-100 text-emerald-800">
        <span class="h-2 w-2 animate-pulse rounded-full bg-emerald-500" aria-hidden="true"></span>{{ t('live') }}
      </span>
    </div>

    <div class="mt-5 flex items-center gap-2">
      <button class="btn-ghost border border-line px-3" :aria-label="t('prev_day')" @click="shift(-1)">{{ lang === 'ar' ? '→' : '←' }}</button>
      <input v-model="date" type="date" class="field max-w-[12rem] text-center font-bold" :aria-label="t('date')" />
      <button class="btn-ghost border border-line px-3" :aria-label="t('next_day')" @click="shift(1)">{{ lang === 'ar' ? '←' : '→' }}</button>
      <button v-if="date !== today" class="btn-ghost" @click="date = today">{{ t('today') }}</button>
    </div>
    <p class="mt-2 font-medium text-muted">{{ fmtDate(date) }}</p>

    <div v-if="loading && !data" class="mt-6 space-y-3" aria-busy="true">
      <div v-for="i in 4" :key="i" class="h-20 animate-pulse rounded-xl2 bg-line/60"></div>
    </div>
    <p v-else-if="!data?.appointments.length" class="mt-10 text-center text-muted">{{ t('no_appointments_day') }}</p>

    <ol v-else class="relative mt-6 space-y-3 border-s-2 border-brand-100 ps-5" aria-live="polite">
      <li v-for="a in data.appointments" :key="a.name" class="relative">
        <span class="absolute -start-[1.72rem] top-5 h-3 w-3 rounded-full border-2 border-surface"
          :class="a.status === 'Cancelled' ? 'bg-line' : 'bg-brand-600'" aria-hidden="true"></span>
        <div v-if="nowMarker === a.name" class="-ms-5 mb-3 flex items-center gap-2 text-xs font-bold text-red-600">
          <span class="h-px flex-1 bg-red-500"></span>{{ t('now') }}
        </div>
        <details class="card group p-4 transition" :class="{ 'opacity-50': a.status === 'Cancelled', 'animate-pulse-ring': a.name === flash }">
          <summary class="flex cursor-pointer list-none items-center gap-3">
            <span class="w-20 shrink-0 text-lg font-bold tabular-nums">{{ fmtTime(a.appointment_time) }}</span>
            <span class="min-w-0 flex-1">
              <span class="block truncate font-bold">{{ a.patient_name }}</span>
              <span class="block truncate text-sm text-muted">{{ a.service_name }} · {{ t('minutes', a.duration) }}</span>
            </span>
            <StatusChip :status="a.status" />
          </summary>
          <div class="mt-3 space-y-3 border-t border-line pt-3 text-sm">
            <p v-if="a.notes" class="whitespace-pre-line text-muted">{{ a.notes }}</p>
            <p class="text-muted">{{ a.name }}<span v-if="a.lead_source"> · {{ a.lead_source }}</span></p>
            <div v-if="data.can_set_status && a.status !== 'Cancelled'" class="flex flex-wrap gap-2">
              <span class="w-full font-medium">{{ t('set_status') }}</span>
              <button v-for="s in data.statuses" :key="s" class="btn-ghost min-h-[40px] border border-line text-sm"
                :disabled="a.status === s || busy === a.name" @click="setStatus(a, s)">
                {{ statusLabel(s) }}
              </button>
            </div>
          </div>
        </details>
      </li>
    </ol>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { call } from '@/api'
import { connected, onRealtime } from '@/socket'
import { useToast } from '@/stores/toast'
import { errorText, lang, statusLabel, t } from '@/i18n'
import { addDaysISO, fmtDate, fmtTime, todayISO } from '@/format'
import StatusChip from '@/components/StatusChip.vue'

const toast = useToast()
const today = todayISO()
const date = ref(today)
const data = ref(null)
const loading = ref(false)
const busy = ref(null)
const flash = ref(null)
const clock = ref(Date.now())

const active = computed(() => (data.value?.appointments || []).filter((a) => a.status !== 'Cancelled'))
// First appointment at/after the current Riyadh time gets the "now" line (today only).
const nowMarker = computed(() => {
  if (date.value !== today || !data.value) return null
  const now = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Riyadh', hour: '2-digit', minute: '2-digit', hour12: false }).format(clock.value)
  return data.value.appointments.find((a) => a.appointment_time >= now)?.name
})

async function load() {
  loading.value = true
  try {
    data.value = await call('doctor.my_day', { date: date.value })
  } catch (e) {
    toast.error(errorText(e))
  } finally {
    loading.value = false
  }
}
watch(date, load, { immediate: true })
const shift = (n) => (date.value = addDaysISO(date.value, n))

async function setStatus(a, status) {
  busy.value = a.name
  try {
    await call('doctor.set_status', { appointment: a.name, status }, { post: true })
    a.status = status
  } catch (e) {
    toast.error(errorText(e))
  } finally {
    busy.value = null
  }
}

const off = onRealtime('clinic_portal:appointment', (msg) => {
  if (msg.date === date.value) {
    flash.value = msg.name
    load()
  }
})
// Reception edits made through clinic's db.set_value paths emit no event → poll as well.
const poll = setInterval(() => {
  clock.value = Date.now()
  if (document.visibilityState === 'visible') load()
}, 60000)
onBeforeUnmount(() => { off(); clearInterval(poll) })
</script>
