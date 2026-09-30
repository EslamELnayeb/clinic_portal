import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { applyLang } from './i18n'
import { initPwa } from './composables/usePwa'
import './index.css'

initPwa() // before mount: `beforeinstallprompt` can fire very early
applyLang()
createApp(App).use(createPinia()).use(router).mount('#app')
