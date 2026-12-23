<template>
  <section>
    <div class="flex flex-wrap items-end gap-3 pt-2">
      <div class="me-auto">
        <span class="badge-pill">{{ t('portal') }}</span>
        <h1 class="mt-3 text-3xl font-extrabold"><span class="grad-text">{{ t('nav.appointments') }}</span></h1>
      </div>
      <UiButton icon="calendar-plus" to="/book" @click="booking.reset()">{{ t('book_now') }}</UiButton>
    </div>

    <div role="tablist" class="seg mt-6">
      <button v-for="s in ['upcoming', 'past']" :key="s" role="tab" :aria-selected="scope === s" @click="scope = s">{{ t(s) }}</button>
    </div>

    <div v-if="loading && !rows.length" class="mt-5 space-y-3" aria-busy="true">
      <div v-for="i in 3" :key="i" class="h-32 animate-pulse rounded-[22px] bg-line/60"></div>
    </div>
    <ErrorState v-else-if="error" class="card mt-5" :error="error" @retry="load" />
    <div v-else-if="!rows.length" class="card mt-5">
      <StateBlock icon="calendar" :title="t(scope === 'past' ? 'empty_past' : 'empty_upcoming')" :text="scope === 'upcoming' ? t('empty_upcoming_sub') : ''">
        <UiButton v-if="scope === 'upcoming'" icon="calendar-plus" to="/book">{{ t('book_now') }}</UiButton>
      </StateBlock>
    </div>

    <ul v-else class="mt-5 space-y-3">
      <li v-for="(a, i) in rows" :key="a.name" class="card animate-rise overflow-hidden rounded-[26px] p-4 transition hover:shadow-lift sm:p-5"
        :class="{ 'ring-2 ring-brand-500/40': a.name === flash, 'opacity-70': a.status === 'Cancelled' }" :style="{ animationDelay: `${i * 30}ms` }">
        <div class="flex items-start gap-4">
          <div class="grid w-[4.5rem] shrink-0 place-items-center rounded-2xl py-2"
            :class="scope === 'upcoming' && a.status !== 'Cancelled' ? 'bg-grad-deep text-white shadow-md' : 'bg-canvas text-ink/70'">
            <span class="text-xs">{{ fmtDayParts(a.appointment_date).weekday }}</span>
            <span class="font-lat text-2xl font-bold tabular-nums">{{ fmtDayParts(a.appointment_date).day }}</span>
            <span class="text-xs">{{ fmtDayParts(a.appointment_date).month }}</span>
          </div>
          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-2">
              <span class="font-lat text-lg font-bold tabular-nums" dir="ltr">{{ fmtTime(a.appointment_time) }}</span>
              <StatusChip :status="a.status" />
            </div>
            <p class="mt-1 font-medium">{{ lang === 'ar' ? a.doctor_display_ar : a.doctor_display_en }}</p>
            <p class="text-sm text-muted">{{ a.service_name }}<span v-if="multiplePatients"> · {{ a.patient_name }}</span></p>
          </div>
        </div>
        <div v-if="scope === 'upcoming'" class="mt-4 flex flex-wrap items-center gap-2 border-t-2 border-dashed border-line pt-3">
          <template v-if="a.can_change">
            <UiButton size="sm" variant="secondary" icon="refresh" @click="reschedule(a)">{{ t('reschedule') }}</UiButton>
            <UiButton size="sm" variant="danger" icon="x" @click="toCancel = a">{{ t('cancel_appointment') }}</UiButton>
          </template>
          <p v-else class="flex items-center gap-2 text-sm text-muted"><Icon name="info" :size="16" />{{ a.change_block_reason || t('call_to_change') }}</p>
        </div>
      </li>
    </ul>

    <Modal :open="!!toCancel" alert :title="t('cancel_q')" @close="toCancel = null">
      <p class="text-muted">{{ toCancel ? t('cancel_q_text', fmtDate(toCancel.appointment_date), fmtTime(toCancel.appointment_time)) : '' }}</p>
      <template #actions>
        <UiButton variant="secondary" class="sm:flex-1" @click="toCancel = null">{{ t('keep') }}</UiButton>
        <UiButton variant="danger" class="sm:flex-1" :loading="cancelling" @click="cancel">{{ t('cancel_appointment') }}</UiButton>
      </template>
    </Modal>
  </section>
</template>

<script setup>
import { track } from '@/analytics'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { call } from '@/api'
import { onRealtime } from '@/socket'
import { useBooking } from '@/stores/booking'
import { useToast } from '@/stores/toast'
import { errorText, lang, t } from '@/i18n'
import { fmtDate, fmtDayParts, fmtTime } from '@/format'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import Modal from '@/components/ui/Modal.vue'
import StateBlock from '@/components/ui/StateBlock.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import StatusChip from '@/components/StatusChip.vue'

const router = useRouter()
const booking = useBooking()
const toast = useToast()
const scope = ref('upcoming')
const rows = ref([])
const loading = ref(false)
const error = ref(null)
const flash = ref(null)
const toCancel = ref(null)
const cancelling = ref(false)
const multiplePatients = computed(() => new Set(rows.value.map((r) => r.client)).size > 1)

async function load() {
  loading.value = true
  error.value = null
  try {
    rows.value = await call('patient.get_appointments', { scope: scope.value })
  } catch (e) {
    error.value = e
  } finally {
    loading.value = false
  }
}
watch(scope, () => { rows.value = []; load() }, { immediate: true })

async function cancel() {
  cancelling.value = true
  try {
    await call('patient.cancel', { appointment: toCancel.value.name }, { post: true })
    track('cancel_appointment')
    toast.success(t('cancel_done'))
    toCancel.value = null
    await load()
  } catch (e) {
    toast.error(errorText(e))
  } finally {
    cancelling.value = false
  }
}

function reschedule(a) {
  booking.startReschedule(a, { doctor: a.physician, name_ar: a.doctor_display_ar, name_en: a.doctor_display_en, photo: a.doctor_photo })
  router.push('/book')
}

const off = onRealtime('clinic_portal:appointment', (msg) => { flash.value = msg.name; load() })
const poll = setInterval(() => document.visibilityState === 'visible' && load(), 60000)
onBeforeUnmount(() => { off(); clearInterval(poll) })
</script>
