import { lang } from './i18n'

const TZ = 'Asia/Riyadh'
const locale = () => (lang.value === 'ar' ? 'ar-SA-u-nu-latn-ca-gregory' : 'en-GB')

/** 'YYYY-MM-DD' of today in Riyadh (not the device timezone). */
export function todayISO() {
  return new Intl.DateTimeFormat('en-CA', { timeZone: TZ }).format(new Date())
}

export function addDaysISO(iso, n) {
  const d = new Date(`${iso}T12:00:00Z`)
  d.setUTCDate(d.getUTCDate() + n)
  return d.toISOString().slice(0, 10)
}

const asDate = (iso) => new Date(`${iso}T12:00:00+03:00`)

export const fmtDate = (iso, opts = { weekday: 'long', day: 'numeric', month: 'long' }) =>
  iso ? new Intl.DateTimeFormat(locale(), { timeZone: TZ, ...opts }).format(asDate(iso)) : ''

export const fmtDayParts = (iso) => ({
  weekday: fmtDate(iso, { weekday: 'short' }),
  day: fmtDate(iso, { day: 'numeric' }),
  month: fmtDate(iso, { month: 'short' }),
})

export function fmtTime(hhmm) {
  if (!hhmm) return ''
  const [h, m] = hhmm.split(':').map(Number)
  const suffix = lang.value === 'ar' ? (h < 12 ? 'ص' : 'م') : h < 12 ? 'AM' : 'PM'
  return `${h % 12 || 12}:${String(m).padStart(2, '0')} ${suffix}`
}

/** Minimal .ics so patients can add the visit to their phone calendar. */
export function icsUrl({ title, date, time, minutes = 30, location = '' }) {
  const start = new Date(`${date}T${time}:00+03:00`)
  const end = new Date(start.getTime() + minutes * 60000)
  const stamp = (d) => d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '')
  const body = [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//clinic_portal//EN', 'BEGIN:VEVENT',
    `UID:${stamp(start)}-${Math.random().toString(36).slice(2)}@clinic_portal`,
    `DTSTAMP:${stamp(new Date())}`, `DTSTART:${stamp(start)}`, `DTEND:${stamp(end)}`,
    `SUMMARY:${title}`, `LOCATION:${location}`, 'END:VEVENT', 'END:VCALENDAR',
  ].join('\r\n')
  return URL.createObjectURL(new Blob([body], { type: 'text/calendar' }))
}
