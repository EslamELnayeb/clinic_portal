<template>
  <div class="w-full max-w-md">
    <div class="card animate-rise rounded-[30px] p-6 shadow-lift sm:p-9">
      <span class="grid h-16 w-16 place-items-center rounded-3xl border border-line bg-surface shadow-soft">
        <img :src="logo" alt="" class="h-10 w-auto" />
      </span>
      <span class="badge-pill mt-6">{{ t('portal') }}</span>

      <p v-if="state === 'checking'" class="mt-6 flex items-center gap-2 text-muted" role="status">
        <Icon name="refresh" class="animate-spin" />{{ t('rp_checking') }}
      </p>

      <template v-else-if="state === 'invalid'">
        <h1 class="mt-3 text-3xl font-extrabold sm:text-4xl"><span class="grad-text">{{ t('rp_invalid_title') }}</span></h1>
        <div class="mt-5 flex items-start gap-3 rounded-2xl bg-red-50 p-4 text-sm font-medium text-red-700" role="alert">
          <Icon name="alert" class="mt-0.5 shrink-0" /><span>{{ t('rp_invalid') }}</span>
        </div>
        <UiButton block size="lg" icon="arrow-up-left" class="mt-6" :to="{ name: 'forgot-password' }">{{ t('rp_new_link') }}</UiButton>
      </template>

      <template v-else-if="state === 'done'">
        <h1 class="mt-3 text-3xl font-extrabold sm:text-4xl"><span class="grad-text">{{ t('rp_done_title') }}</span></h1>
        <div class="mt-5 flex items-start gap-3 rounded-2xl bg-emerald-50 p-4 text-sm font-medium leading-relaxed text-emerald-800" role="status">
          <Icon name="check-circle" class="mt-0.5 shrink-0" /><span>{{ t('rp_done') }}</span>
        </div>
        <UiButton block size="lg" icon="arrow-up-left" class="mt-6" :to="{ name: 'login' }">{{ t('login') }}</UiButton>
      </template>

      <template v-else>
        <h1 class="mt-3 text-3xl font-extrabold sm:text-4xl"><span class="grad-text">{{ t('rp_title') }}</span></h1>
        <p class="mt-2 leading-relaxed text-muted">{{ t('rp_sub') }}</p>

        <div v-if="formError" class="mt-5 flex items-start gap-3 rounded-2xl bg-red-50 p-4 text-sm font-medium text-red-700" role="alert">
          <Icon name="alert" class="mt-0.5 shrink-0" /><span>{{ formError }}</span>
        </div>

        <form class="mt-6 space-y-4" novalidate @submit.prevent="submit">
          <UiField v-model="form.password" :label="t('choose_password')" icon="lock" type="password" dir="ltr" autocomplete="new-password"
            :hint="t('password_rules')" :error="errors.password" @blur="check('password')" />
          <UiField v-model="form.password2" :label="t('confirm_password')" icon="lock" type="password" dir="ltr" autocomplete="new-password"
            :error="errors.password2" @blur="check('password2')" />
          <UiButton type="submit" block size="lg" icon="arrow-up-left" class="!mt-6" :loading="busy">{{ busy ? t('rp_saving') : t('rp_save') }}</UiButton>
        </form>
      </template>

      <div v-if="state !== 'done'" class="mt-6 border-t border-line pt-6 text-center">
        <UiButton variant="secondary" block icon="chevron-left" :to="{ name: 'login' }">{{ t('back_to_login') }}</UiButton>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { call } from '@/api'
import { errorText, t } from '@/i18n'
import { useSession } from '@/stores/session'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiField from '@/components/ui/UiField.vue'

const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
const route = useRoute()
const router = useRouter()
const session = useSession()
// The token is kept in memory only: it is removed from the address bar and history straight away.
const token = String(route.query.token || '')
const state = ref('checking') // checking | form | invalid | done
const form = reactive({ password: '', password2: '' })
const errors = reactive({ password: '', password2: '' })
const busy = ref(false)
const formError = ref('')

const rules = {
  password: (v) => (!v ? t('v_required') : v.length < 6 ? t('v_password_len') : ''),
  password2: (v) => (!v ? t('v_required') : v !== form.password ? t('v_password_match') : ''),
}
const check = (f) => (errors[f] = form[f] ? rules[f](form[f]) : errors[f])

onMounted(async () => {
  if (route.query.token) router.replace({ name: 'reset-password', query: {} })
  if (!token) return (state.value = 'invalid')
  try {
    const res = await call('auth.check_reset_token', { token }, { post: true })
    state.value = res?.valid ? 'form' : 'invalid'
  } catch (e) {
    state.value = 'form' // can't tell (network, rate limit): the reset itself checks the link again
    formError.value = e?.kind === 'rate' ? t('err.rate') : errorText(e)
  }
})

async function submit() {
  if (busy.value) return
  formError.value = ''
  for (const f of Object.keys(rules)) errors[f] = rules[f](form[f])
  if (Object.values(errors).some(Boolean)) return
  busy.value = true
  try {
    await call('auth.reset_password', { token, new_password: form.password }, { post: true })
    state.value = 'done'
    session.apply(null) // the reset signed this account out on every device, this one included
    setTimeout(() => router.currentRoute.value.name === 'reset-password' && router.replace({ name: 'login' }), 6000)
  } catch (e) {
    if (e?.excType === 'InvalidResetLink') state.value = 'invalid'
    else formError.value = e?.kind === 'rate' ? t('err.rate') : e?.kind === 'validation' ? t('rp_weak') : errorText(e)
  } finally {
    busy.value = false
    form.password = form.password2 = ''
  }
}
</script>
