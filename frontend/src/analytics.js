// Google Analytics 4 (gtag.js) + Google Tag Manager for the patient portal, with Consent Mode v2.
// Same order and storage key as the public website (templates/clinic/analytics_head.html + core.js), so a
// visitor answers the cookie banner once for both. IDs come from Clinic Portal Settings via the boot JSON
// (www/portal.py); nothing loads when analytics is off.
//
// Privacy: events carry generic fields only (event name, language, page type, channel). Never send names,
// National ID / Iqama, mobile numbers, appointment IDs, services, doctors or free text.
import { ref } from 'vue'
import { getBoot } from './api'
import { lang } from './i18n'

const KEY = 'cp_consent'
const CONSENT_KEYS = ['ad_storage', 'ad_user_data', 'ad_personalization', 'analytics_storage']
// Doctors' and staff screens are not tracked.
const isUntracked = () => location.pathname.startsWith('/portal/doctor')

let enabled = false
export const consentOpen = ref(false)
export const privacyUrl = ref('')

function readConsent() {
  try { return localStorage.getItem(KEY) } catch { return null }
}

function consentState(value) {
  return Object.fromEntries(CONSENT_KEYS.map((k) => [k, value]))
}

function addScript(src) {
  const s = document.createElement('script')
  s.async = true
  s.src = src
  document.head.appendChild(s)
}

export function initAnalytics() {
  const cfg = getBoot()?.analytics
  if (!cfg || !(cfg.gtm || cfg.ga4) || isUntracked() || window.gtag) return
  enabled = true
  privacyUrl.value = cfg.privacy_url || ''
  window.dataLayer = window.dataLayer || []
  // gtag must push the `arguments` object itself (not an array) for gtag.js to read it.
  window.gtag = function gtag() { window.dataLayer.push(arguments) } // eslint-disable-line prefer-rest-params
  window.gtag('consent', 'default', { ...consentState('denied'), wait_for_update: 500 })
  const saved = readConsent()
  if (saved === 'granted') window.gtag('consent', 'update', consentState('granted'))
  if (cfg.ga4) {
    window.gtag('js', new Date())
    window.gtag('config', cfg.ga4)
    addScript(`https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(cfg.ga4)}`)
  }
  if (cfg.gtm) {
    window.dataLayer.push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' })
    addScript(`https://www.googletagmanager.com/gtm.js?id=${encodeURIComponent(cfg.gtm)}`)
  }
  consentOpen.value = !saved

  // Call / WhatsApp / email links anywhere in the portal.
  document.addEventListener('click', (e) => {
    const a = e.target.closest?.('a[href]')
    if (!a) return
    const href = a.getAttribute('href') || ''
    const channel = href.startsWith('tel:') ? 'phone' : href.startsWith('mailto:') ? 'email' : href.startsWith('https://wa.me/') ? 'whatsapp' : ''
    if (channel) track('contact_click', { channel })
  }, true)
}

export function setConsent(value) {
  try { localStorage.setItem(KEY, value) } catch { /* private mode: asked again next visit */ }
  if (enabled) window.gtag('consent', 'update', consentState(value))
  consentOpen.value = false
}

/** Send a generic event to GA4 (gtag) and to GTM (dataLayer custom event). */
export function track(event, params = {}) {
  if (!enabled || isUntracked()) return
  const p = { language: lang.value, page_type: 'portal', ...params }
  try {
    window.gtag('event', event, p)
    window.dataLayer.push({ event, ...p })
  } catch { /* analytics must never break the portal */ }
}
