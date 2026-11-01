<template>
  <div class="w-full max-w-md">
    <div class="card animate-rise rounded-[30px] p-6 shadow-lift sm:p-9">
      <span class="grid h-16 w-16 place-items-center rounded-3xl border border-line bg-surface shadow-soft">
        <img :src="logo" alt="" class="h-10 w-auto" />
      </span>
      <span class="badge-pill mt-6">{{ t('portal') }}</span>
      <h1 class="mt-3 text-3xl font-extrabold sm:text-4xl"><span class="grad-text">{{ t('welcome_back') }}</span></h1>
      <p class="mt-2 leading-relaxed text-muted">{{ t('login_sub') }}</p>

      <div v-if="formError" class="mt-5 flex items-start gap-3 rounded-2xl bg-red-50 p-4 text-sm font-medium text-red-700" role="alert">
        <Icon name="alert" class="mt-0.5 shrink-0" /><span>{{ formError }}</span>
      </div>

      <form class="mt-6 space-y-4" novalidate @submit.prevent="submit">
        <UiField v-model.trim="form.id_no" :label="t('id_no')" icon="id-card" dir="ltr" inputmode="numeric" autocomplete="username"
          maxlength="12" placeholder="1XXXXXXXXX" :error="errors.id_no" :hint="t('id_hint')" @blur="check('id_no')" />
        <UiField v-model.trim="form.mobile" :label="t('mobile')" icon="phone" dir="ltr" type="tel" inputmode="tel" autocomplete="tel-national"
          maxlength="14" placeholder="05XXXXXXXX" :error="errors.mobile" @blur="check('mobile')" />
        <UiField v-model="form.password" :label="t('password')" icon="lock" type="password" dir="ltr" autocomplete="current-password"
          :error="errors.password" @blur="check('password')" />
        <div class="!mt-2 flex justify-end">
          <RouterLink :to="{ name: 'forgot-password' }" class="inline-flex min-h-[44px] items-center text-sm font-bold text-brand-700 hover:underline focus-visible:underline">{{ t('forgot_password') }}</RouterLink>
        </div>
        <UiButton type="submit" block size="lg" icon="arrow-up-left" class="!mt-4" :loading="busy">{{ busy ? t('signing_in') : t('login') }}</UiButton>
      </form>

      <p class="mt-4 flex items-center justify-center gap-1.5 text-xs font-medium text-muted"><Icon name="shield" :size="14" class="text-emerald-600" />{{ t('secure_note') }}</p>

      <div class="mt-6 border-t border-line pt-6 text-center">
        <p class="text-muted">{{ t('no_account') }}</p>
        <UiButton variant="secondary" block class="mt-3" icon="user" :to="{ name: 'register', query: $route.query }">{{ t('register') }}</UiButton>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call } from '@/api'
import { homeFor, safeRedirect } from '@/router'
import { useSession } from '@/stores/session'
import { errorText, t } from '@/i18n'
import { isValidSaudiId, normalizeDigits, normalizeMobile } from '@/validation'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiField from '@/components/ui/UiField.vue'

const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
const route = useRoute()
const router = useRouter()
const session = useSession()
const form = reactive({ id_no: '', mobile: '', password: '' })
const errors = reactive({ id_no: '', mobile: '', password: '' })
const busy = ref(false)
const formError = ref('')

const rules = {
  id_no: (v) => (!v ? t('v_required') : !isValidSaudiId(normalizeDigits(v)) ? t('v_id') : ''),
  mobile: (v) => (!v ? t('v_required') : !normalizeMobile(v) ? t('v_mobile') : ''),
  password: (v) => (!v ? t('v_required') : ''),
}
const check = (f) => (errors[f] = form[f] ? rules[f](form[f]) : errors[f])

async function submit() {
  if (busy.value) return
  formError.value = ''
  for (const f of Object.keys(rules)) errors[f] = rules[f](form[f])
  if (Object.values(errors).some(Boolean)) return
  busy.value = true
  try {
    const res = await call('auth.login', {
      id_no: normalizeDigits(form.id_no), mobile: normalizeMobile(form.mobile), password: form.password,
    }, { post: true })
    session.signedIn(res)
    router.replace(safeRedirect(route.query.redirect) || homeFor(session))
  } catch (e) {
    formError.value = errorText(e)
    form.password = ''
  } finally {
    busy.value = false
  }
}
</script>
