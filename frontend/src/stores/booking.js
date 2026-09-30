import { defineStore } from 'pinia'

// Wizard state survives reloads and the profile-completion detour (sessionStorage, this tab only).
const KEY = 'cp_booking_v2'
const empty = () => ({ service: null, provider: null, autoProvider: false, date: null, time: null, customer: null, reschedule: null })

function restore() {
  try {
    return { ...empty(), ...JSON.parse(sessionStorage.getItem(KEY) || '{}') }
  } catch {
    return empty()
  }
}

export const STEPS = ['service', 'provider', 'datetime', 'confirm']

export const useBooking = defineStore('booking', {
  state: restore,
  getters: {
    step: (s) => (!s.service ? 0 : !s.provider ? 1 : !s.date || !s.time ? 2 : 3),
  },
  actions: {
    persist() {
      try { sessionStorage.setItem(KEY, JSON.stringify(this.$state)) } catch { /* ignore */ }
    },
    setService(service, providers) {
      // Only one provider offers it → choose it for the patient and skip that step.
      const only = providers.length === 1 ? providers[0] : null
      Object.assign(this, { service, provider: only, autoProvider: !!only, date: null, time: null })
      this.persist()
    },
    setProvider(p) { Object.assign(this, { provider: p, autoProvider: false, date: null, time: null }); this.persist() },
    setDate(d) { Object.assign(this, { date: d, time: null }); this.persist() },
    setTime(t) { this.time = t; this.persist() },
    goTo(step) {
      if (step <= 0) Object.assign(this, { service: null, provider: null, autoProvider: false, date: null, time: null })
      else if (step === 1) Object.assign(this, { provider: null, autoProvider: false, date: null, time: null })
      else if (step === 2) this.time = null
      this.persist()
    },
    startReschedule(appt, provider) {
      Object.assign(this, empty(), {
        service: { name: appt.service, label: appt.service_name },
        provider,
        customer: appt.client,
        reschedule: { name: appt.name, date: appt.appointment_date, time: appt.appointment_time },
      })
      this.persist()
    },
    reset() { this.$patch(empty()); this.persist() },
  },
})
