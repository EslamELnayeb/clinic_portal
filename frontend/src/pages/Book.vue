<template>
  <!-- Success -->
  <section v-if="done" class="card mx-auto max-w-md animate-rise p-8 text-center" role="status">
    <div class="mx-auto grid h-20 w-20 animate-pop place-items-center rounded-full bg-grad text-white shadow-lg shadow-brand-600/30">
      <Icon name="check" :size="40" :stroke="3" />
    </div>
    <h1 class="mt-6 font-display text-2xl font-bold">{{ t(done.rescheduled ? 'rescheduled_title' : 'booked_title') }}</h1>
    <p class="mt-1 text-muted">{{ t('booked_text', done.name) }}</p>
    <div class="mt-6 rounded-2xl bg-canvas p-4 text-start">
      <SummaryRow icon="calendar" :value="fmtDate(done.date)" />
      <SummaryRow icon="clock" :value="fmtTime(done.time)" />
      <SummaryRow icon="stethoscope" :value="done.providerName" />
      <SummaryRow icon="sparkles" :value="done.serviceLabel" />
    </div>
    <div class="mt-6 grid gap-2">
      <UiButton icon="calendar" to="/appointments">{{ t('view_appointments') }}</UiButton>
      <UiButton variant="secondary" icon="download" :href="done.ics" :download="`${done.name}.ics`">{{ t('add_calendar') }}</UiButton>
      <UiButton variant="ghost" to="/" @click="booking.reset()">{{ t('back_home') }}</UiButton>
    </div>
  </section>

  <section v-else>
    <div class="mb-5 flex items-center gap-3">
      <div class="flex-1 pt-2">
        <span class="badge-pill">{{ t('portal') }}</span>
        <h1 class="mt-3 text-3xl font-extrabold"><span class="grad-text">{{ t('nav.book') }}</span></h1>
      </div>
      <span v-if="booking.step === 2 && connected && !waDoctor" class="chip gap-1.5 bg-emerald-100 text-emerald-800">
        <span class="h-2 w-2 animate-pulse rounded-full bg-emerald-500" aria-hidden="true"></span>{{ t('live') }}
      </span>
    </div>

    <div v-if="booking.reschedule" class="mb-4 flex items-center gap-3 rounded-2xl bg-accent-400/20 p-3 text-sm font-medium">
      <Icon name="refresh" class="shrink-0" />
      {{ t('rescheduling', `${fmtDate(booking.reschedule.date, { day: 'numeric', month: 'long' })} · ${fmtTime(booking.reschedule.time)}`) }}
    </div>

    <!-- Catalog states -->
    <div v-if="catalogLoading" class="space-y-3" aria-busy="true">
      <div class="h-12 animate-pulse rounded-xl bg-line/60"></div>
      <div v-for="i in 5" :key="i" class="h-16 animate-pulse rounded-2xl bg-line/60"></div>
    </div>
    <ErrorState v-else-if="catalogError" class="card" :error="catalogError" @retry="loadCatalog" />
    <div v-else-if="!bookingEnabled" class="card">
      <StateBlock icon="calendar" tone="warning" :title="t('booking_closed_title')" :text="t('booking_closed_text')"><ContactButtons /></StateBlock>
    </div>
    <div v-else-if="!groups.length && !groupCategories.length" class="card">
      <StateBlock icon="calendar" :title="t('empty_services_title')" :text="t('empty_services_text')"><ContactButtons /></StateBlock>
    </div>

    <template v-else>
      <Stepper :steps="stepLabels" :current="booking.step" :label="t('nav.book')" :clickable="!booking.reschedule" @go="goTo" />

      <!-- Chosen so far -->
      <div v-if="booking.step > 0" class="mt-4 flex flex-wrap gap-2">
        <button v-if="!booking.reschedule" class="chip-btn" @click="goTo(0)"><Icon name="sparkles" :size="16" />{{ booking.service.label }}<span class="text-brand-600">· {{ t('change') }}</span></button>
        <span v-else class="chip-btn"><Icon name="sparkles" :size="16" />{{ booking.service.label }}</span>
        <button v-if="booking.provider && !booking.reschedule && !booking.autoProvider" class="chip-btn" @click="goTo(1)">
          <Icon name="stethoscope" :size="16" />{{ providerName(booking.provider) }}<span class="text-brand-600">· {{ t('change') }}</span>
        </button>
        <span v-else-if="booking.provider" class="chip-btn"><Icon name="stethoscope" :size="16" />{{ providerName(booking.provider) }}</span>
      </div>

      <!-- Doctor booked via WhatsApp only (Website Doctor): no services, dates or slots, a WhatsApp button instead -->
      <div v-if="waDoctor" class="card mt-6">
        <StateBlock icon="message" tone="warning" :title="t('wa_only_title')" :text="t('wa_only_text', providerName(waDoctor))">
          <UiButton v-if="waNumber" icon="message" :href="`https://wa.me/${waNumber}`" target="_blank" rel="noopener">
            {{ t('wa_only_button') }} <bdi dir="ltr">{{ waNumber }}</bdi>
          </UiButton>
          <UiButton v-if="!booking.reschedule" variant="secondary" @click="leaveWaDoctor">{{ t('wa_only_other') }}</UiButton>
        </StateBlock>
      </div>

      <!-- 0 · Service -->
      <div v-else-if="booking.step === 0" class="mt-6">
        <h2 class="text-xl font-bold">{{ t('choose_service') }}</h2>
        <div class="relative mt-4">
          <Icon name="search" class="pointer-events-none absolute start-4 top-1/2 -translate-y-1/2 text-muted" />
          <input v-model="query" type="search" class="field ps-12" :placeholder="t('search_service')" :aria-label="t('search_service')" />
        </div>
        <div v-if="preferred" class="mt-4 flex flex-wrap items-center gap-2">
          <span class="chip-btn"><Icon name="stethoscope" :size="16" />{{ t('doctor_services', providerName(preferred)) }}</span>
          <button class="chip-btn text-brand-700" @click="preferDoctor = null"><Icon name="x" :size="16" />{{ t('all_doctors') }}</button>
        </div>
        <div v-if="!query && !preferred && groups.length > 1" class="mt-4 inline-flex w-full rounded-2xl bg-line/50 p-1 sm:w-auto" role="tablist">
          <button v-for="(g, i) in groups" :key="g.group" role="tab" :aria-selected="groupIndex === i"
            class="min-h-[44px] flex-1 rounded-xl px-4 font-bold transition sm:flex-none"
            :class="groupIndex === i ? 'bg-surface text-brand-700 shadow-sm' : 'text-muted'" @click="groupIndex = i">
            {{ groupLabel(g.group) }}
          </button>
        </div>

        <!-- The clinic's services as published on the website (Website Service → Booking Items),
             each offered only by the doctors who cover it -->
        <template v-if="shownCategories.length">
          <h3 v-if="visibleServices.length" class="mb-2 mt-5 text-sm font-bold text-muted">{{ t('categories') }}</h3>
          <div v-else class="mt-5"></div>
          <div v-if="!openCategory" class="grid gap-2 sm:grid-cols-2" role="radiogroup" :aria-label="t('categories')">
            <ChoiceCard v-for="c in shownCategories" :key="c.name" :title="catTitle(c)"
              :subtitle="c.items.length > 1 ? t('visit_types', c.items.length) : ''"
              :selected="booking.item?.category === c.name" @click="chooseCategory(c)" />
          </div>
          <div v-else>
            <button class="chip-btn" @click="closeCategory"><Icon name="chevron-left" :size="16" />{{ t('all_categories') }}</button>
            <h3 ref="visitHead" tabindex="-1" class="mt-4 text-lg font-bold outline-none">{{ catTitle(openCategory) }} · {{ t('choose_visit_type') }}</h3>
            <div class="mt-3 grid gap-2 sm:grid-cols-2" role="radiogroup" :aria-label="t('choose_visit_type')">
              <ChoiceCard v-for="i in openCategory.items" :key="i.id" :title="itemLabel(i)"
                :subtitle="i.duration ? t('minutes', i.duration) : ''" :selected="booking.item?.id === i.id"
                @click="chooseItem(openCategory, i)" />
            </div>
          </div>
        </template>

        <template v-if="!openCategory && visibleServices.length">
          <template v-if="!query && !preferred && popular.length">
            <h3 class="mb-2 mt-5 text-sm font-bold text-muted">{{ t('popular') }}</h3>
            <div class="flex flex-wrap gap-2">
              <button v-for="s in popular" :key="s.name" class="chip-choice" @click="chooseService(s)">{{ s.label }}</button>
            </div>
            <h3 class="mb-2 mt-6 text-sm font-bold text-muted">{{ t('all_services') }}</h3>
          </template>
          <div v-else class="mt-5"></div>
          <div class="grid gap-2 sm:grid-cols-2" role="radiogroup" :aria-label="t('choose_service')">
            <ChoiceCard v-for="s in shownServices" :key="s.name" :title="s.label" :selected="booking.service?.name === s.name"
              @click="chooseService(s)" />
          </div>
          <UiButton v-if="shownServices.length < visibleServices.length" variant="secondary" block class="mt-3" @click="showAll = true">
            {{ t('show_all', visibleServices.length) }}
          </UiButton>
        </template>
        <StateBlock v-else-if="!openCategory && !shownCategories.length" icon="search"
          :title="query.trim() ? t('no_results', query) : t('empty_services_title')" />
      </div>

      <!-- 1 · Provider -->
      <div v-else-if="booking.step === 1" class="mt-6">
        <h2 class="text-xl font-bold">{{ t('choose_provider') }}</h2>
        <div class="mt-4 grid gap-3 sm:grid-cols-2" role="radiogroup" :aria-label="t('choose_provider')">
          <ChoiceCard v-for="p in serviceProviders" :key="p.doctor" :title="providerName(p)"
            :subtitle="p.whatsapp_only ? t('wa_only_badge') : providerSubtitle(p)" :selected="booking.provider?.doctor === p.doctor" @click="booking.setProvider(p)">
            <template #leading>
              <Avatar :name="p.name_en || p.name_ar" :src="p.photo" :size="64" :icon="p.kind === 'Doctor' ? null : 'sparkles'" />
            </template>
          </ChoiceCard>
        </div>
      </div>

      <!-- 2 · Day & time -->
      <div v-else-if="booking.step === 2" class="mt-6">
        <p v-if="booking.autoProvider" class="mb-4 flex items-center gap-2 text-sm text-muted">
          <Icon name="info" :size="18" />{{ t('only_provider', providerName(booking.provider)) }}
        </p>
        <h2 class="text-xl font-bold">{{ t('choose_date') }}</h2>

        <div v-if="dates.loading && !dates.list.length" class="mt-4 flex gap-2 overflow-hidden" aria-busy="true">
          <div v-for="i in 7" :key="i" class="h-24 w-[4.5rem] shrink-0 animate-pulse rounded-2xl bg-line/60"></div>
        </div>
        <ErrorState v-else-if="dates.error" :error="dates.error" @retry="loadDates()" />
        <template v-else>
          <div class="-mx-4 mt-4 flex snap-x gap-2 overflow-x-auto px-4 pb-2 [scrollbar-width:none]" role="radiogroup" :aria-label="t('choose_date')">
            <button v-for="d in dateStrip" :key="d.date" type="button" role="radio" :aria-checked="booking.date === d.date"
              :disabled="!d.count" :aria-label="`${fmtDate(d.date)} — ${d.count ? t('slots_count', d.count) : t('no_slots_day')}`"
              class="flex min-h-[96px] w-[4.5rem] shrink-0 snap-start flex-col items-center justify-center gap-0.5 rounded-2xl border transition disabled:cursor-not-allowed disabled:opacity-40"
              :class="booking.date === d.date ? 'border-cta bg-cta text-white shadow-md' : 'border-line bg-surface hover:border-brand-500'"
              @click="booking.setDate(d.date)">
              <span class="text-xs font-medium" :class="booking.date === d.date ? 'text-white/85' : 'text-muted'">{{ fmtDayParts(d.date).weekday }}</span>
              <span class="font-display text-2xl font-bold tabular-nums">{{ fmtDayParts(d.date).day }}</span>
              <span class="text-[11px]" :class="booking.date === d.date ? 'text-white/85' : 'text-muted'">{{ fmtDayParts(d.date).month }}</span>
              <span v-if="d.count" class="mt-0.5 h-1.5 w-1.5 rounded-full" :class="booking.date === d.date ? 'bg-white' : 'bg-emerald-500'" aria-hidden="true"></span>
            </button>
            <button v-if="canLoadMore" type="button" class="flex min-h-[96px] w-[4.5rem] shrink-0 flex-col items-center justify-center gap-1 rounded-2xl border border-dashed border-line text-xs font-bold text-brand-700 hover:border-brand-500"
              @click="loadMore">
              <Icon name="chevron-right" />{{ t('more_days') }}
            </button>
          </div>
          <StateBlock v-if="!dates.list.some((d) => d.count)" icon="calendar" :title="t('no_dates_title')" :text="t('no_dates_text')">
            <UiButton v-if="canLoadMore" variant="secondary" @click="loadMore">{{ t('more_days') }}</UiButton>
          </StateBlock>
        </template>

        <!-- Time -->
        <div v-if="booking.date" class="mt-6">
          <h2 class="text-xl font-bold">{{ t('choose_time') }}</h2>
          <p class="text-muted">{{ fmtDate(booking.date) }}</p>
          <div v-if="slots.loading && !slots.data" class="mt-4 grid grid-cols-3 gap-2 sm:grid-cols-5" aria-busy="true">
            <div v-for="i in 9" :key="i" class="h-12 animate-pulse rounded-xl bg-line/60"></div>
          </div>
          <ErrorState v-else-if="slots.error" :error="slots.error" @retry="loadSlots" />
          <StateBlock v-else-if="!slots.data?.slots.length" icon="clock" :title="t('no_slots_title')" :text="t('no_slots_text')" />
          <div v-else class="mt-4 space-y-5">
            <div v-for="part in slotParts" :key="part.key">
              <h3 class="mb-2 text-sm font-bold text-muted">{{ t(part.key) }}</h3>
              <div class="grid grid-cols-3 gap-2 sm:grid-cols-5" role="radiogroup" :aria-label="t(part.key)">
                <button v-for="s in part.slots" :key="s.time" type="button" role="radio" :aria-checked="booking.time === s.time"
                  class="min-h-[52px] rounded-xl border text-base font-bold tabular-nums transition active:scale-[.97]"
                  :class="booking.time === s.time ? 'animate-pop border-cta bg-cta text-white' : 'border-line bg-surface hover:border-brand-500 hover:bg-brand-50'"
                  @click="booking.setTime(s.time)">
                  {{ fmtTime(s.time) }}
                </button>
              </div>
            </div>
          </div>
          <p class="sr-only" aria-live="polite">{{ announce }}</p>
        </div>
      </div>

      <!-- 3 · Confirm -->
      <div v-else class="mx-auto mt-6 max-w-lg">
        <div class="card p-6">
          <h2 class="text-xl font-bold">{{ t('review_title') }}</h2>
          <div class="mt-4 divide-y divide-line">
            <SummaryRow icon="sparkles" :label="t('service')" :value="booking.service.label" />
            <SummaryRow icon="stethoscope" :label="t('provider')" :value="providerName(booking.provider)" />
            <SummaryRow icon="calendar" :label="t('date')" :value="fmtDate(booking.date)" />
            <SummaryRow icon="clock" :label="t('time')" :value="fmtTime(booking.time)" />
            <SummaryRow v-if="slots.data?.duration" icon="info" :label="t('duration')" :value="t('minutes', slots.data.duration)" />
          </div>
          <div v-if="!booking.reschedule && patients.length > 1" class="mt-4">
            <label for="patient" class="label">{{ t('booking_for') }}</label>
            <select id="patient" v-model="customer" class="field">
              <option v-for="p in patients" :key="p.customer" :value="p.customer">{{ p.customer_name }}</option>
            </select>
          </div>
          <div class="mt-6 flex gap-2">
            <UiButton variant="secondary" icon="chevron-left" :disabled="submitting" @click="goTo(2)">{{ t('back') }}</UiButton>
            <UiButton class="flex-1" size="lg" :loading="submitting" @click="submit">
              {{ t(booking.reschedule ? 'confirm_reschedule' : 'confirm_booking') }}
            </UiButton>
          </div>
        </div>
      </div>

      <div v-if="booking.step > 0 && booking.step < 3 && !booking.reschedule && !waDoctor" class="mt-6">
        <UiButton variant="ghost" icon="chevron-left" @click="goTo(booking.step - 1 - (booking.step === 2 && booking.autoProvider ? 1 : 0))">{{ t('back') }}</UiButton>
      </div>
    </template>
  </section>
</template>

<script setup>
import { track } from '@/analytics'
import { computed, defineComponent, h, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call, getBoot } from '@/api'
import { connected, onRealtime } from '@/socket'
import { useBooking } from '@/stores/booking'
import { useSession } from '@/stores/session'
import { useToast } from '@/stores/toast'
import { errorText, lang, t } from '@/i18n'
import { addDaysISO, fmtDate, fmtDayParts, fmtTime, icsUrl, todayISO } from '@/format'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import ChoiceCard from '@/components/ui/ChoiceCard.vue'
import Avatar from '@/components/ui/Avatar.vue'
import Stepper from '@/components/ui/Stepper.vue'
import StateBlock from '@/components/ui/StateBlock.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import ContactButtons from '@/components/ui/ContactButtons.vue'

const booking = useBooking()
const session = useSession()
const toast = useToast()

const SummaryRow = defineComponent({
  props: { icon: String, label: String, value: String },
  setup: (p) => () => h('div', { class: 'flex items-center gap-3 py-2.5' }, [
    h('span', { class: 'grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700' }, [h(Icon, { name: p.icon, size: 18 })]),
    h('div', { class: 'min-w-0 flex-1' }, [
      p.label ? h('p', { class: 'text-xs text-muted' }, p.label) : null,
      h('p', { class: 'font-bold' }, p.value),
    ]),
  ]),
})

const stepLabels = computed(() => [t('step_service'), t('step_provider'), `${t('step_date')} ${lang.value === 'ar' ? 'و' : '& '}${t('step_time')}`, t('step_confirm')])

// --- catalog (one request) ---------------------------------------------------------
const catalog = ref({ groups: [], providers: {}, categories: [] })
const catalogLoading = ref(true)
const catalogError = ref(null)
const bookingEnabled = ref(true)
async function loadCatalog() {
  catalogLoading.value = true
  catalogError.value = null
  try {
    const res = await call('public.get_booking_catalog')
    catalog.value = res
    bookingEnabled.value = res.booking_enabled
  } catch (e) {
    catalogError.value = e
  } finally {
    catalogLoading.value = false
  }
}

const GROUP_LABELS = { 'خدمات الاسنان': { ar: 'الأسنان', en: 'Dental' } }
const groupLabel = (g) => GROUP_LABELS[g]?.[lang.value] || g || '—'
const groupIndex = ref(0)
const query = ref('')
const norm = (s) => (s || '').toLowerCase().replace(/[أإآ]/g, 'ا').replace(/ة/g, 'ه').replace(/ى/g, 'ي').replace(/[ً-ْ]/g, '')
// Plain clinic services. The default service only stands behind the website services (categories),
// so it is not listed on its own.
const groups = computed(() =>
  catalog.value.groups
    .map((g) => ({ ...g, services: g.services.filter((s) => s.name !== catalog.value.default_service) }))
    .filter((g) => g.services.length))
const allServices = computed(() => groups.value.flatMap((g) => g.services))
// Deep links from the public website: /portal/book?q=<search>&group=dental&doctor=<Doctor>
const route = useRoute()
const router = useRouter()
const preferDoctor = ref(null)
const preferred = computed(() => (preferDoctor.value && catalog.value.providers[preferDoctor.value]) || null)
// Care Navigator: /portal/book?item=<Booking Item>[&ch=web][&doctor=] (q/group/doctor: legacy, one release).
function applyDeepLink() {
  const { q, group, doctor, item, ch } = route.query
  if (!q && !group && !doctor && !item) return
  router.replace({ name: 'book' }) // apply once; a reload keeps the wizard's own saved progress
  if (booking.reschedule) return
  booking.reset()
  const groupName = { dental: 'خدمات الاسنان' }[group]
  const gi = groups.value.findIndex((g) => g.group === groupName)
  if (gi >= 0) groupIndex.value = gi
  if (doctor && catalog.value.providers[doctor]) preferDoctor.value = String(doctor)
  const found = item && findItem(String(item))
  const flag = ch === 'web' ? 'web' : 'mobile'
  if (found && found.category[flag] && found.item[flag]) {
    chooseItem(found.category, found.item, ch === 'web' ? 'Website' : 'Portal')
    return
  }
  // no (longer a) Booking Item: fall back to the search, unless it would find nothing
  if (q && matches(String(q).slice(0, 60))) query.value = String(q).slice(0, 60)
}

// --- categories (Website Service → Booking Items) --------------------------------------
const pick = (o, base) => (lang.value === 'en' && o[`${base}_en`]) || o[`${base}_ar`]
const catTitle = (c) => (pick(c, 'title') || '').replace(/[\u200b-\u200f\u2060\ufeff]/g, '').trim()
const itemLabel = (i) => pick(i, 'label')
const groupCategories = computed(() => {
  const group = groups.value[groupIndex.value]?.group
  return (catalog.value.categories || [])
    .filter((c) => c.mobile && (!c.group || c.group === group || groups.value.length < 2))
    .map((c) => ({ ...c, items: c.items.filter((i) => i.mobile) }))
    .filter((c) => c.items.length)
})
const mobileCategories = computed(() =>
  (catalog.value.categories || [])
    .filter((c) => c.mobile)
    .map((c) => ({ ...c, items: c.items.filter((i) => i.mobile) }))
    .filter((c) => c.items.length))
const categoryHits = (list, q) =>
  list.filter((c) => [c.title_ar, c.title_en, ...c.items.flatMap((i) => [i.label_ar, i.label_en])].some((x) => norm(x).includes(q)))
// What the service step lists: the open tab's categories; a search looks in all of them; a "book with
// this doctor" link keeps only what that doctor covers.
const shownCategories = computed(() => {
  const q = norm(query.value.trim())
  if (preferred.value) {
    const mine = mobileCategories.value
      .map((c) => ({ ...c, items: c.items.filter((i) => i.providers.includes(preferred.value.doctor)) }))
      .filter((c) => c.items.length)
    const hits = q ? categoryHits(mine, q) : mine
    return hits.length ? hits : mine // doctor doesn't offer the searched service → show all of theirs
  }
  return q ? categoryHits(mobileCategories.value, q) : groupCategories.value
})
const matches = (text) => {
  const q = norm(text.trim())
  return !!q && (categoryHits(mobileCategories.value, q).length > 0 || allServices.value.some((s) => norm(s.label).includes(q)))
}
function findItem(id) {
  for (const category of catalog.value.categories || []) {
    const item = category.items.find((i) => i.id === id)
    if (item) return { category, item }
  }
  return null
}
const openCategory = ref(null)
const visitHead = ref(null)
watch(groupIndex, () => (openCategory.value = null))
function chooseCategory(c) {
  if (c.items.length === 1) return chooseItem(c, c.items[0])
  openCategory.value = c
  nextTick(() => visitHead.value?.focus()) // move focus to the new question
}
function closeCategory() { openCategory.value = null }
function chooseItem(c, i, channel = 'Portal') {
  const providers = i.providers.map((d) => catalog.value.providers[d]).filter(Boolean)
  const label = c.items.length > 1 ? `${catTitle(c)} · ${itemLabel(i)}` : catTitle(c)
  booking.setService({ name: i.service, label }, providers, { item: { id: i.id, category: c.name, label }, channel })
  const mine = preferred.value && providers.find((p) => p.doctor === preferred.value.doctor)
  if (mine && booking.provider?.doctor !== mine.doctor) booking.setProvider(mine)
  openCategory.value = null
  query.value = ''
}
const visibleServices = computed(() => {
  const q = norm(query.value.trim())
  if (preferred.value) {
    const mine = allServices.value.filter((s) => s.providers.includes(preferred.value.doctor))
    const hits = q ? mine.filter((s) => norm(s.label).includes(q)) : mine
    return hits.length ? hits : mine // doctor doesn't offer the searched service → show all of theirs
  }
  if (q) return allServices.value.filter((s) => norm(s.label).includes(q))
  return groups.value[groupIndex.value]?.services || []
})
const showAll = ref(false)
watch([groupIndex, query], () => (showAll.value = false))
const shownServices = computed(() => (showAll.value || query.value.trim() ? visibleServices.value : visibleServices.value.slice(0, 12)))
const popular = computed(() => (groups.value[groupIndex.value]?.services || []).filter((s) => s.popular))

function chooseService(s) {
  const providers = s.providers.map((d) => catalog.value.providers[d]).filter(Boolean)
  booking.setService({ name: s.name, label: s.label }, providers)
  const mine = preferred.value && providers.find((p) => p.doctor === preferred.value.doctor)
  if (mine && booking.provider?.doctor !== mine.doctor) booking.setProvider(mine)
  query.value = ''
}
const serviceProviders = computed(() => {
  if (booking.item) {
    const found = findItem(booking.item.id)
    return (found?.item.providers || []).map((d) => catalog.value.providers[d]).filter(Boolean)
  }
  const s = allServices.value.find((x) => x.name === booking.service?.name)
  return (s?.providers || []).map((d) => catalog.value.providers[d]).filter(Boolean)
})
// "Booking via WhatsApp only" doctor: chosen in the wizard, the only one offering the service, or
// opened by a "book with this doctor" link. Always read from the fresh catalog, not the saved choice.
const waDoctor = computed(() => {
  const chosen = booking.provider && (catalog.value.providers[booking.provider.doctor] || booking.provider)
  if (chosen?.whatsapp_only) return chosen
  return booking.step === 0 && preferred.value?.whatsapp_only ? preferred.value : null
})
const waNumber = computed(() => waDoctor.value?.whatsapp_number || getBoot()?.clinic?.whatsapp || '')
function leaveWaDoctor() {
  preferDoctor.value = null
  if (booking.provider) booking.goTo(booking.autoProvider ? 0 : 1)
}
const providerName = (p) => (p ? (lang.value === 'ar' ? p.name_ar : p.name_en || p.name_ar) : '')
const providerSubtitle = (p) =>
  [lang.value === 'ar' ? p.title_ar : p.title_en || p.title_ar, p.kind === 'Doctor' ? t('kind_doctor') : t('kind_resource'), t('minutes', p.slot_minutes)]
    .filter(Boolean).join(' · ')

// --- dates & slots -------------------------------------------------------------------
const dates = reactive({ list: [], cursor: null, windowEnd: null, loading: false, error: null })
const canLoadMore = computed(() => dates.windowEnd && dates.cursor && addDaysISO(dates.cursor, 14) <= dates.windowEnd)
const dateStrip = computed(() => dates.list)

async function loadDates(append = false) {
  if (waDoctor.value) return // booked via WhatsApp only: nothing to load
  dates.loading = true
  dates.error = null
  const from = append ? addDaysISO(dates.cursor, 14) : todayISO()
  try {
    const res = await call('public.get_available_dates', {
      doctor: booking.provider.doctor, service: booking.service.name, from_date: from, days: 14, ...itemParams(),
    })
    const counts = Object.fromEntries(res.dates.map((d) => [d.date, d.count]))
    const days = []
    for (let i = 0; i < 14; i++) {
      const d = addDaysISO(from, i)
      if (res.window_end && d > res.window_end) break
      days.push({ date: d, count: counts[d] || 0 })
    }
    dates.list = append ? [...dates.list, ...days] : days
    dates.cursor = from
    dates.windowEnd = res.window_end
    // Pre-select the earliest available day so times show immediately.
    if (!booking.date || !dates.list.some((d) => d.date === booking.date && d.count)) {
      const first = dates.list.find((d) => d.count)
      if (first) booking.setDate(first.date)
    }
  } catch (e) {
    dates.error = e
  } finally {
    dates.loading = false
  }
}
const loadMore = () => loadDates(true)

const slots = reactive({ data: null, loading: false, error: null })
const announce = ref('')
async function loadSlots() {
  if (!booking.date || !booking.provider || waDoctor.value) return
  slots.loading = true
  slots.error = null
  try {
    slots.data = await call('public.get_slots', { doctor: booking.provider.doctor, service: booking.service.name, date: booking.date, ...itemParams() })
    announce.value = t('slots_count', slots.data.slots.length)
    if (booking.time && !slots.data.slots.some((s) => s.time === booking.time)) {
      booking.setTime(null)
      toast.error(t('slot_just_taken'))
    }
  } catch (e) {
    slots.error = e
  } finally {
    slots.loading = false
  }
}
// Booking Item (Care Navigator): the server checks it and uses its length. Not for reschedules
// (the server keeps the booked length).
const itemParams = () => (booking.item && !booking.reschedule ? { booking_item: booking.item.id, channel: booking.channel } : {})
const slotParts = computed(() => {
  const list = slots.data?.slots || []
  return [
    { key: 'morning', slots: list.filter((s) => s.time < '12:00') },
    { key: 'evening', slots: list.filter((s) => s.time >= '12:00') },
  ].filter((p) => p.slots.length)
})

watch(() => [booking.step, booking.provider?.doctor], ([step], [prevStep] = []) => {
  if (step === 2 && (prevStep !== 2 || !dates.list.length)) loadDates()
}, { immediate: false })
watch(() => booking.date, (d, old) => { if (d && d !== old) { slots.data = null; loadSlots() } })

function goTo(step) {
  if (step === 1 && booking.autoProvider) step = 0
  booking.goTo(step)
}

// --- realtime: someone else booked / cancelled for this provider ----------------------
const off = onRealtime('clinic_portal:slots_changed', ({ doctor, date }) => {
  if (doctor !== booking.provider?.doctor || booking.step < 2) return
  if (date === booking.date) loadSlots()
  const day = dates.list.find((d) => d.date === date)
  if (day) loadDates()
})
const poll = setInterval(() => !connected.value && booking.step >= 2 && document.visibilityState === 'visible' && loadSlots(), 30000)
const onVisible = () => document.visibilityState === 'visible' && booking.step >= 2 && loadSlots()
document.addEventListener('visibilitychange', onVisible)
onBeforeUnmount(() => { off(); clearInterval(poll); document.removeEventListener('visibilitychange', onVisible) })

// --- submit --------------------------------------------------------------------------
const patients = ref([])
const customer = ref(null)
const submitting = ref(false)
const done = ref(null)

async function submit() {
  if (submitting.value) return
  submitting.value = true
  try {
    let res
    if (booking.reschedule) {
      res = await call('patient.reschedule', { appointment: booking.reschedule.name, date: booking.date, time: booking.time }, { post: true })
      res.name = booking.reschedule.name
    } else {
      res = await call('patient.book', {
        customer: customer.value, doctor: booking.provider.doctor, service: booking.service.name, date: booking.date, time: booking.time,
        ...itemParams(), channel: booking.channel, booking_reason: booking.reason || undefined,
      }, { post: true })
    }
    // Generic only: no service, doctor, date or appointment ID goes to analytics.
    track(booking.reschedule ? 'reschedule_appointment' : 'book_appointment', booking.reschedule ? {} : { channel: booking.channel || '' })
    const pName = providerName(booking.provider)
    done.value = {
      name: res.name, date: booking.date, time: booking.time, providerName: pName, serviceLabel: booking.service.label,
      rescheduled: !!booking.reschedule,
      ics: icsUrl({ title: `${booking.service.label} — ${pName}`, date: booking.date, time: booking.time, minutes: slots.data?.duration || 30 }),
    }
    booking.reset()
  } catch (e) {
    toast.error(errorText(e))
    if (e.isSlotTaken || e.kind === 'conflict') {
      booking.goTo(2)
      loadSlots()
    }
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  await loadCatalog()
  applyDeepLink()
  if (booking.step === 2) loadDates()
  if (booking.step === 3) loadSlots()
  if (session.isPatient) {
    patients.value = await session.loadPatients().catch(() => [])
    customer.value = booking.customer || patients.value[0]?.customer || null
  }
})
</script>

<style scoped>
.chip-btn { @apply inline-flex min-h-[36px] items-center gap-1.5 rounded-full border border-line bg-surface px-3 text-sm font-medium; }
button.chip-btn:hover { @apply border-brand-500; }
.chip-choice { @apply inline-flex min-h-[40px] items-center rounded-full border border-brand-100 bg-brand-50 px-4 text-sm font-bold text-brand-700 transition hover:border-brand-500 active:scale-[.97]; }
</style>
