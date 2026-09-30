import { computed, reactive } from 'vue'

// Captured as early as possible (initPwa runs in main.js before mount): `beforeinstallprompt`
// fires once, often before any component exists.
const state = reactive({
  deferred: null, // BeforeInstallPromptEvent (Chrome, Edge, Samsung Internet, Opera…)
  installed: false,
  bannerClosed: false, // per page load only: the banner comes back on every reload until installed
  sheet: false, // step-by-step instructions (iOS, or browsers without a native prompt)
})

const KEY_INSTALLED = 'cp_pwa_installed'
const safeGet = (k) => { try { return localStorage.getItem(k) } catch { return null } }
const safeSet = (k, v) => { try { localStorage.setItem(k, v) } catch { /* private mode */ } }

const ua = navigator.userAgent || ''
export const isIOS = /iphone|ipad|ipod/i.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
export const isIOSSafari = isIOS && /safari/i.test(ua) && !/crios|fxios|edgios|opios|gsa\//i.test(ua)
const isAndroid = /android/i.test(ua)
const isSamsung = /samsungbrowser/i.test(ua)
const isFirefox = /firefox|fxios/i.test(ua)
const isMacSafari = !isIOS && /macintosh/i.test(ua) && /safari/i.test(ua) && !/chrome|chromium|edg|firefox/i.test(ua)
const isChromium = /chrome|chromium|crios|edg/i.test(ua) && !isSamsung

/** Which instructions to show when the browser gives us no native install prompt. */
export const platform = isIOS ? 'ios'
  : isSamsung ? 'samsung'
  : isAndroid && isFirefox ? 'android-firefox'
  : isAndroid ? 'android'
  : isMacSafari ? 'mac-safari'
  : isChromium ? 'desktop'
  : 'unsupported'

export const isStandalone = () =>
  window.matchMedia?.('(display-mode: standalone)').matches ||
  window.matchMedia?.('(display-mode: minimal-ui)').matches ||
  window.navigator.standalone === true

export function initPwa() {
  state.installed = isStandalone() || safeGet(KEY_INSTALLED) === '1'
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault() // our own banner/button instead of the mini-infobar
    state.deferred = e
    // The browser only offers the prompt when the app is NOT installed: trust it over our flag
    // (the patient may have uninstalled).
    state.installed = false
    safeSet(KEY_INSTALLED, '0')
  })
  window.addEventListener('appinstalled', () => {
    state.installed = true
    state.deferred = null
    state.sheet = false
    safeSet(KEY_INSTALLED, '1')
  })
  if (isStandalone()) safeSet(KEY_INSTALLED, '1')

  // The worker lives at /api/method/... (see clinic_portal/api/pwa.py) so it can control /portal.
  if ('serviceWorker' in navigator && import.meta.env.PROD) {
    window.addEventListener('load', () => {
      navigator.serviceWorker
        .register('/api/method/clinic_portal.api.pwa.service_worker', { scope: '/portal', updateViaCache: 'none' })
        .then((reg) => {
          // An installed app can stay open for days: look for a new version whenever it comes back.
          document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && reg.update().catch(() => {}))
        })
        .catch(() => {})
    })
  }
}

export function usePwa() {
  /** Show install UI at all? Hidden only once the app is installed / running installed. */
  const canInstall = computed(() => !state.installed && !isStandalone())
  const showBanner = computed(() => canInstall.value && !state.bannerClosed)
  const hasNativePrompt = computed(() => !!state.deferred)

  async function install() {
    if (state.deferred) {
      const e = state.deferred
      state.deferred = null // a prompt can be used once
      e.prompt()
      const choice = await e.userChoice.catch(() => null)
      if (choice?.outcome === 'accepted') {
        state.installed = true
        safeSet(KEY_INSTALLED, '1')
      }
      return choice?.outcome || null
    }
    state.sheet = true // manual steps for this browser
    return null
  }
  const closeBanner = () => { state.bannerClosed = true }
  return { state, canInstall, showBanner, hasNativePrompt, install, closeBanner, platform, isIOSSafari }
}
