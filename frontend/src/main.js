import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { applyLang } from './i18n'
import { initPwa } from './composables/usePwa'
import { initAnalytics } from './analytics'
import './index.css'

initPwa() // before mount: `beforeinstallprompt` can fire very early
applyLang()
initAnalytics() // GA4 + GTM with Consent Mode v2, only when enabled in Clinic Portal Settings
createApp(App).use(createPinia()).use(router).mount('#app')
