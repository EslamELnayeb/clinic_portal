<template>
  <!-- Cookie consent (Google Consent Mode v2). Shared choice with the public website: localStorage cp_consent. -->
  <Transition name="install">
    <aside v-if="consentOpen" class="fixed inset-x-3 z-[45] mx-auto max-w-lg bottom-[max(0.75rem,env(safe-area-inset-bottom))] sm:bottom-6"
      role="region" :aria-label="t('consent_label')">
      <div class="glass flex flex-wrap items-center gap-3 rounded-[22px] p-4 shadow-lift">
        <p class="min-w-[14rem] flex-1 text-sm leading-relaxed text-ink/80">
          {{ t('consent_text') }}
          <a v-if="privacyUrl" :href="privacyUrl" class="font-bold text-brand-700 underline underline-offset-2">{{ t('consent_privacy') }}</a>
        </p>
        <div class="flex shrink-0 gap-2">
          <UiButton size="sm" class="!bg-cta !text-white hover:!bg-cta-hover" @click="setConsent('granted')">{{ t('consent_accept') }}</UiButton>
          <UiButton size="sm" variant="secondary" @click="setConsent('denied')">{{ t('consent_decline') }}</UiButton>
        </div>
      </div>
    </aside>
  </Transition>
</template>

<script setup>
import { consentOpen, privacyUrl, setConsent } from '@/analytics'
import { t } from '@/i18n'
import UiButton from './ui/UiButton.vue'
</script>
