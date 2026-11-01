<template>
  <div class="w-full max-w-md">
    <div class="card animate-rise rounded-[30px] p-6 shadow-lift sm:p-9">
      <span class="grid h-16 w-16 place-items-center rounded-3xl border border-line bg-surface shadow-soft">
        <img :src="logo" alt="" class="h-10 w-auto" />
      </span>
      <span class="badge-pill mt-6">{{ t('portal') }}</span>

      <!-- Sent: the same message whatever happened (it never says whether an account exists). -->
      <template v-if="sent">
        <h1 class="mt-3 text-3xl font-extrabold sm:text-4xl"><span class="grad-text">{{ t('fp_sent_title') }}</span></h1>
        <div class="mt-5 flex items-start gap-3 rounded-2xl bg-emerald-50 p-4 text-sm font-medium leading-relaxed text-emerald-800" role="status">
          <Icon name="check-circle" class="mt-0.5 shrink-0" /><span>{{ t('fp_sent') }}</span>
        </div>
      </template>

      <template v-else>
        <h1 class="mt-3 text-3xl font-extrabold sm:text-4xl"><span class="grad-text">{{ t('fp_title') }}</span></h1>
        <p class="mt-2 leading-relaxed text-muted">{{ t('fp_sub') }}</p>

        <div v-if="formError" class="mt-5 flex items-start gap-3 rounded-2xl bg-red-50 p-4 text-sm font-medium text-red-700" role="alert">
          <Icon name="alert" class="mt-0.5 shrink-0" /><span>{{ formError }}</span>
        </div>

        <form class="mt-6 space-y-4" novalidate @submit.prevent="submit">
          <UiField v-model.trim="form.id_no" :label="t('id_no')" icon="id-card" dir="ltr" inputmode="numeric" autocomplete="username"
            maxlength="12" placeholder="1XXXXXXXXX" :error="errors.id_no" :hint="t('id_hint')" @blur="check('id_no')" />
          <UiField v-model.trim="form.email" :label="t('email_on_file')" icon="message" type="email" dir="ltr" inputmode="email" autocomplete="email"
            maxlength="140" placeholder="name@example.com" :error="errors.email" @blur="check('email')" />
          <UiButton type="submit" block size="lg" icon="arrow-up-left" class="!mt-6" :loading="busy">{{ busy ? t('fp_sending') : t('fp_send') }}</UiButton>
        </form>
      </template>

      <div class="mt-6 rounded-2xl border border-line bg-surface p-4">
        <p class="text-sm leading-relaxed text-muted">{{ t('fp_no_email') }}</p>
        <div class="mt-3 flex flex-wrap gap-2"><ContactButtons compact /></div>
      </div>

      <div class="mt-6 border-t border-line pt-6 text-center">
        <UiButton variant="secondary" block icon="chevron-left" :to="{ name: 'login' }">{{ t('back_to_login') }}</UiButton>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { call } from '@/api'
import { errorText, lang, t } from '@/i18n'
import { isValidSaudiId, normalizeDigits } from '@/validation'
import ContactButtons from '@/components/ui/ContactButtons.vue'
import Icon from '@/components/ui/Icon.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiField from '@/components/ui/UiField.vue'

const logo = `${import.meta.env.BASE_URL}brand/logo-mark.webp`
const form = reactive({ id_no: '', email: '' })
const errors = reactive({ id_no: '', email: '' })
const busy = ref(false)
const sent = ref(false)
const formError = ref('')

const rules = {
  id_no: (v) => (!v ? t('v_required') : !isValidSaudiId(normalizeDigits(v)) ? t('v_id') : ''),
  email: (v) => (!v ? t('v_required') : !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? t('v_email') : ''),
}
const check = (f) => (errors[f] = form[f] ? rules[f](form[f]) : errors[f])

async function submit() {
  if (busy.value) return
  formError.value = ''
  for (const f of Object.keys(rules)) errors[f] = rules[f](form[f])
  if (Object.values(errors).some(Boolean)) return
  busy.value = true
  try {
    await call('auth.request_password_reset', {
      id_no: normalizeDigits(form.id_no), email: form.email.toLowerCase(), lang: lang.value,
    }, { post: true })
    sent.value = true
  } catch (e) {
    // Only format problems and rate limits come back as errors; both are safe to show.
    formError.value = e?.kind === 'rate' ? t('err.rate') : e?.kind === 'validation' ? t('fp_check_details') : errorText(e)
  } finally {
    busy.value = false
  }
}
</script>
