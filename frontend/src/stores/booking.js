import { defineStore } from 'pinia'

// Wizard state survives reloads and the profile-completion detour (sessionStorage, this tab only).
// v3 adds the Care Navigator choice (item = Booking Item of a service category, reason, path,
// channel). v2 is still read once as a fallback (one release) and never written.
const KEY = 'cp_booking_v3'
const LEGACY_KEY = 'cp_booking_v2'
const empty = () => ({
  service: null, provider: null, autoProvider: false, date: null, time: null, customer: null, reschedule: null,
  item: null, reason: null, path: 'Direct', channel: 'Portal',
})

function restore() {
  try {
    const saved = sessionStorage.getItem(KEY) || sessionStorage.getItem(LEGACY_KEY) || '{}'
    return { ...empty(), ...JSON.parse(saved) }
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
    // extra: { item: {id, category, label}, channel } for a Booking Item; omitted for a plain service.
    setService(service, providers, extra = {}) {
      // Only one provider offers it → choose it for the patient and skip that step.
      const only = providers.length === 1 ? providers[0] : null
      Object.assign(this, {
        service, provider: only, autoProvider: !!only, date: null, time: null,
        item: extra.item || null, channel: extra.channel || 'Portal', path: this.reason ? 'Guided' : 'Direct',
      })
      this.persist()
    },
    setProvider(p) { Object.assign(this, { provider: p, autoProvider: false, date: null, time: null }); this.persist() },
    setDate(d) { Object.assign(this, { date: d, time: null }); this.persist() },
    setTime(t) { this.time = t; this.persist() },
    goTo(step) {
      if (step <= 0) Object.assign(this, { service: null, provider: null, autoProvider: false, date: null, time: null, item: null })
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
    reset() {
      this.$patch(empty())
      this.persist()
      try { sessionStorage.removeItem(LEGACY_KEY) } catch { /* ignore */ }
    },
  },
})
