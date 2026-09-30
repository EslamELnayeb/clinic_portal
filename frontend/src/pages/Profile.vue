<template>
  <div class="mx-auto max-w-2xl space-y-5">
    <section class="card relative overflow-hidden rounded-[30px] bg-hero p-6">
      <div aria-hidden="true" class="absolute -end-10 -top-14 h-44 w-44 rounded-full bg-deco-2 blur-2xl"></div>
      <div class="relative flex items-center gap-4">
        <span class="grid h-16 w-16 shrink-0 place-items-center rounded-3xl bg-grad-deep text-2xl font-extrabold text-white shadow-md">{{ initial }}</span>
        <div class="min-w-0">
          <span class="badge-pill">{{ t('my_profile') }}</span>
          <h1 class="mt-2 truncate text-2xl font-extrabold">{{ session.fullName }}</h1>
        </div>
      </div>
    </section>

    <div v-if="$route.query.welcome && !loading" class="flex items-start gap-3 rounded-2xl bg-brand-50 p-4 text-brand-900" role="status">
      <Icon name="check-circle" class="mt-0.5 shrink-0 text-brand-600" />
      <p class="font-medium">{{ t('existing_file_text') }}</p>
    </div>
    <div v-if="missing.length" class="flex items-start gap-3 rounded-2xl bg-amber-50 p-4 text-amber-900" role="status">
      <Icon name="file" class="mt-0.5 shrink-0 text-amber-700" />
      <div><p class="font-bold">{{ t('complete_profile_title') }}</p><p class="text-sm">{{ t('complete_profile_text') }}</p></div>
    </div>

    <section class="card rounded-[26px] p-5 sm:p-7">
      <h2 class="mb-5 flex items-center gap-2 text-lg font-extrabold"><Icon name="user" :size="20" class="text-brand-600" />{{ t('personal_info') }}</h2>
      <div v-if="loading" class="space-y-3" aria-busy="true">
        <div v-for="i in 5" :key="i" class="h-12 animate-pulse rounded-xl bg-line/60"></div>
      </div>
      <ErrorState v-else-if="loadError" :error="loadError" @retry="load" />
      <form v-else novalidate @submit.prevent="save">
        <PatientFields v-model="form" :errors="errors" :options="options" :editable="editable"
          :fields="['full_name', 'gender', 'date_of_birth', 'city', 'district', 'email']" />
        <p v-if="editable.length < 7" class="mt-4 flex items-center gap-2 text-sm text-muted"><Icon name="lock" :size="16" />{{ t('locked_hint') }}</p>
        <UiButton type="submit" block size="lg" class="mt-6" :loading="busy">{{ missing.length ? t('complete_profile') : t('save') }}</UiButton>
      </form>
    </section>

    <section class="card rounded-[26px] p-5 sm:p-6">
      <h2 class="mb-4 flex items-center gap-2 text-lg font-extrabold"><Icon name="contrast" :size="20" class="text-brand-600" />{{ t('appearance') }}</h2>
      <AppearancePicker />
    </section>

    <section class="card rounded-[26px] p-5 sm:p-6">
      <h2 class="mb-4 flex items-center gap-2 text-lg font-extrabold"><Icon name="smartphone" :size="20" class="text-brand-600" />{{ t('app_section') }}</h2>
      <InstallCard />
    </section>

    <section class="card divide-y divide-line overflow-hidden rounded-[26px]">
      <a href="/" class="flex min-h-[56px] items-center gap-3 px-5 font-medium hover:bg-canvas"><Icon name="globe" class="text-muted" />{{ t('website') }}</a>
      <button class="flex min-h-[56px] w-full items-center gap-3 px-5 font-medium text-red-700 hover:bg-red-50" @click="session.logout()">
        <Icon name="logout" />{{ t('logout') }}
      </button>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call } from '@/api'
import { safeRedirect } from '@/router'
import { useSession } from '@/stores/session'
import { useToast } from '@/stores/toast'
import { errorText, t } from '@/i18n'
import { profileRules } from '@/profile'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import ErrorState from '@/components/ui/ErrorState.vue'
import PatientFields from '@/components/PatientFields.vue'
import InstallCard from '@/components/InstallCard.vue'
import AppearancePicker from '@/components/AppearancePicker.vue'

const route = useRoute()
const router = useRouter()
const session = useSession()
const toast = useToast()
const form = reactive({ full_name: '', gender: '', date_of_birth: '', city: '', district: '', email: '' })
const errors = reactive({})
const options = ref(null)
const editable = ref([])
const missing = ref([])
const loading = ref(true)
const loadError = ref(null)
const busy = ref(false)
const initial = computed(() => (session.fullName || '?').trim().charAt(0))

function apply(p) {
  const v = p.values || {}
  Object.assign(form, {
    full_name: v.customer_name || '', gender: v.gender || '', date_of_birth: v.date_of_birth || '',
    city: v.city || '', district: v.district || '', email: v.email || '',
  })
  editable.value = p.editable
  missing.value = p.missing
  session.profileMissing = p.missing
}

async function load() {
  loading.value = true
  loadError.value = null
  try {
    const [p, o] = await Promise.all([call('patient.get_profile'), options.value || call('public.get_registration_options')])
    options.value = o
    apply(p)
  } catch (e) {
    loadError.value = e
  } finally {
    loading.value = false
  }
}
onMounted(load)

const key = (f) => (f === 'full_name' ? 'customer_name' : f)
async function save() {
  const rules = profileRules(options.value)
  const fields = Object.keys(form).filter((f) => editable.value.includes(key(f)))
  let ok = true
  for (const f of fields) {
    errors[f] = rules[f](form[f])
    if (errors[f]) ok = false
  }
  if (!ok) return
  busy.value = true
  try {
    const p = await call('patient.complete_profile', Object.fromEntries(fields.map((f) => [f, form[f]])), { post: true })
    apply(p)
    toast.success(t('saved'))
    if (!p.missing.length && route.query.next) router.replace(safeRedirect(route.query.next) || '/')
  } catch (e) {
    toast.error(errorText(e))
  } finally {
    busy.value = false
  }
}
</script>
