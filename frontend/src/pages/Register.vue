<template>
  <div class="w-full max-w-lg">
    <div class="card animate-rise rounded-[30px] p-6 shadow-lift sm:p-9">
      <span class="badge-pill">{{ t('portal') }}</span>
      <h1 class="mt-3 text-3xl font-extrabold"><span class="grad-text">{{ t('reg_title') }}</span></h1>
      <p class="mt-2 leading-relaxed text-muted">{{ t('reg_sub') }}</p>
      <Stepper class="mt-6" :steps="[t('reg_step_id'), t('reg_step_details'), t('reg_step_password')]" :current="step"
        :label="t('reg_title')" @go="goBack" />

      <div v-if="formError" class="mt-5 flex items-start gap-3 rounded-2xl bg-red-50 p-4 text-sm font-medium text-red-700" role="alert">
        <Icon name="alert" class="mt-0.5 shrink-0" />
        <div class="flex-1">
          <p>{{ formError }}</p>
          <div v-if="showContact" class="mt-3 flex flex-wrap gap-2"><ContactButtons /></div>
        </div>
      </div>

      <form class="mt-6 space-y-4" novalidate @submit.prevent="next">
        <!-- 1: ID-first -->
        <template v-if="step === 0">
          <UiField v-model.trim="form.id_no" :label="t('id_no')" icon="id-card" dir="ltr" inputmode="numeric" maxlength="12"
            placeholder="1XXXXXXXXX" autocomplete="username" :error="errors.id_no" :hint="t('id_hint')" @blur="check('id_no')" />
          <UiField v-model.trim="form.mobile" :label="t('mobile')" icon="phone" dir="ltr" type="tel" inputmode="tel" maxlength="14"
            placeholder="05XXXXXXXX" autocomplete="tel-national" :error="errors.mobile" @blur="check('mobile')" />
        </template>

        <!-- 2a: existing file -->
        <template v-else-if="step === 1 && status === 'existing'">
          <div class="flex items-start gap-3 rounded-2xl bg-brand-50 p-4 text-brand-900">
            <Icon name="check-circle" class="mt-0.5 shrink-0 text-brand-600" />
            <div><p class="font-bold">{{ t('existing_file_title') }}</p><p class="text-sm">{{ t('existing_file_text') }}</p></div>
          </div>
          <template v-if="needsDob">
            <p class="text-sm text-muted">{{ t('existing_needs_dob') }}</p>
            <UiField v-model="form.date_of_birth" :label="t('date_of_birth')" type="date" :max="today" :error="errors.date_of_birth" />
          </template>
        </template>

        <!-- 2b: new patient -->
        <template v-else-if="step === 1">
          <div class="flex items-start gap-3 rounded-2xl bg-brand-50 p-4 text-brand-900">
            <Icon name="user" class="mt-0.5 shrink-0 text-brand-600" />
            <div><p class="font-bold">{{ t('new_file_title') }}</p><p class="text-sm">{{ t('new_file_text') }}</p></div>
          </div>
          <PatientFields v-model="form" :errors="errors" :options="options" />
        </template>

        <!-- 3: password -->
        <template v-else>
          <UiField v-model="form.password" :label="t('choose_password')" icon="lock" type="password" dir="ltr" autocomplete="new-password"
            :hint="t('password_rules')" :error="errors.password" @blur="check('password')" />
          <UiField v-model="form.password2" :label="t('confirm_password')" icon="lock" type="password" dir="ltr" autocomplete="new-password"
            :error="errors.password2" @blur="check('password2')" />
        </template>

        <div class="flex gap-2 pt-2">
          <UiButton v-if="step > 0" variant="secondary" icon="chevron-left" :disabled="busy" @click="goBack(step - 1)">{{ t('back') }}</UiButton>
          <UiButton type="submit" class="flex-1" size="lg" :loading="busy" :icon="step < 2 ? 'arrow-up-left' : 'check'">
            {{ busy ? (step === 2 ? t('creating') : t('checking')) : step === 2 ? t('create_account') : t('continue') }}
          </UiButton>
        </div>
      </form>

      <p class="mt-4 flex items-center justify-center gap-1.5 text-xs font-medium text-muted"><Icon name="shield" :size="14" class="text-emerald-600" />{{ t('secure_note') }}</p>
      <div class="mt-5 border-t border-line pt-5 text-center">
        <span class="text-muted">{{ t('have_account') }}</span>
        <RouterLink :to="{ name: 'login', query: $route.query }" class="ms-1 font-bold text-brand-700 hover:underline">{{ t('login') }}</RouterLink>
      </div>
    </div>
  </div>
</template>

<script setup>
import { track } from '@/analytics'
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call } from '@/api'
import { safeRedirect } from '@/router'
import { useSession } from '@/stores/session'
import { useToast } from '@/stores/toast'
import { errorText, t } from '@/i18n'
import { todayISO } from '@/format'
import { isValidSaudiId, normalizeDigits, normalizeMobile } from '@/validation'
import { profileRules } from '@/profile'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiField from '@/components/ui/UiField.vue'
import Stepper from '@/components/ui/Stepper.vue'
import ContactButtons from '@/components/ui/ContactButtons.vue'
import PatientFields from '@/components/PatientFields.vue'

const route = useRoute()
const router = useRouter()
const session = useSession()
const toast = useToast()
const today = todayISO()

const step = ref(0)
const status = ref(null) // existing | new
const needsDob = ref(false)
const options = ref(null)
const busy = ref(false)
const formError = ref('')
const showContact = ref(false)
const form = reactive({ id_no: '', mobile: '', full_name: '', gender: '', date_of_birth: '', city: '', district: '', email: '', password: '', password2: '' })
const errors = reactive({})

const base = {
  id_no: (v) => (!v ? t('v_required') : !isValidSaudiId(normalizeDigits(v)) ? t('v_id') : ''),
  mobile: (v) => (!v ? t('v_required') : !normalizeMobile(v) ? t('v_mobile') : ''),
  password: (v) => (!v ? t('v_required') : v.length < 6 ? t('v_password_len') : ''),
  password2: (v) => (!v ? t('v_required') : v !== form.password ? t('v_password_match') : ''),
}
const check = (f) => { if (form[f]) errors[f] = base[f](form[f]) }
function validate(fields, rules) {
  let ok = true
  for (const f of fields) {
    errors[f] = rules[f](form[f])
    if (errors[f]) ok = false
  }
  return ok
}

function goBack(i) {
  if (i < step.value) { step.value = i; formError.value = '' }
}

async function next() {
  if (busy.value) return
  formError.value = ''
  showContact.value = false
  if (step.value === 0) return checkId()
  if (step.value === 1) {
    if (status.value === 'existing') {
      if (needsDob.value && !validate(['date_of_birth'], { date_of_birth: (v) => (!v ? t('v_required') : '') })) return
    } else if (!validate(['full_name', 'gender', 'date_of_birth', 'city', 'district', 'email'], profileRules(options.value))) return
    step.value = 2
    return
  }
  if (!validate(['password', 'password2'], base)) return
  return register()
}

async function checkId() {
  if (!validate(['id_no', 'mobile'], base)) return
  busy.value = true
  try {
    const [res, opts] = await Promise.all([
      call('auth.check_id', { id_no: normalizeDigits(form.id_no), mobile: normalizeMobile(form.mobile) }, { post: true }),
      options.value ? Promise.resolve(options.value) : call('public.get_registration_options'),
    ])
    options.value = opts
    if (res.status === 'registered') {
      toast.show(t('already_registered'), 'info', 7000)
      return router.replace({ name: 'login', query: route.query })
    }
    status.value = res.status
    needsDob.value = !!res.needs_dob
    step.value = 1
  } catch (e) {
    formError.value = errorText(e)
    showContact.value = e.excType === 'ContactReception'
  } finally {
    busy.value = false
  }
}

async function register() {
  busy.value = true
  try {
    const payload = {
      id_no: normalizeDigits(form.id_no), mobile: normalizeMobile(form.mobile), password: form.password,
      ...(status.value === 'existing'
        ? { date_of_birth: form.date_of_birth || undefined }
        : { full_name: form.full_name, gender: form.gender, date_of_birth: form.date_of_birth, city: form.city, district: form.district, email: form.email || undefined }),
    }
    const res = await call('auth.register', payload, { post: true })
    session.signedIn(res)
    track('sign_up', { method: 'id_pin' })
    // Existing patients review their pre-filled file; new patients with gaps complete it.
    if (status.value === 'existing' || res.missing?.length) return router.replace({ name: 'profile', query: { welcome: 1 } })
    router.replace(safeRedirect(route.query.redirect) || { name: 'home' })
  } catch (e) {
    formError.value = errorText(e)
    showContact.value = ['ContactReception', 'DetailsMismatch'].includes(e.excType)
    if (e.excType === 'AlreadyRegistered') setTimeout(() => router.replace({ name: 'login' }), 2500)
    if (e.excType === 'DetailsMismatch') step.value = 1
  } finally {
    busy.value = false
  }
}
</script>
