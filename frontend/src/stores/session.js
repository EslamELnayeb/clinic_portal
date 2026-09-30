import { defineStore } from 'pinia'
import { call, getBoot, setCsrf } from '@/api'

export const useSession = defineStore('session', {
  state: () => ({
    loaded: false, user: null, fullName: '', isPatient: false, isDoctor: false, patients: [], profileMissing: [],
  }),
  getters: {
    loggedIn: (s) => !!s.user,
    firstName: (s) => (s.fullName || '').split(' ')[0],
  },
  actions: {
    apply(info) {
      this.user = info?.user || null
      this.fullName = info?.full_name || ''
      this.isPatient = !!info?.is_patient
      this.isDoctor = !!info?.is_doctor
      if (info?.patients) this.patients = info.patients
      this.profileMissing = info?.profile_missing || info?.missing || []
      this.loaded = true
    },
    async init() {
      const boot = getBoot()
      if (boot?.session) this.apply(boot.session)
      else await this.refresh()
    },
    async refresh() {
      this.apply(await call('auth.session_info'))
    },
    /** After login/register: adopt the new session in place — no full page reload. */
    signedIn(res) {
      setCsrf(res?.csrf_token)
      this.apply(res)
    },
    async loadPatients() {
      if (this.isPatient && !this.patients.length) await this.refresh()
      return this.patients
    },
    async logout() {
      await call('logout', {}, { post: true, full: true }).catch(() => {})
      try { sessionStorage.clear() } catch { /* ignore */ }
      window.location.replace('/portal/login')
    },
  },
})
