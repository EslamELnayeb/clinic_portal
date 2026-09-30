// Client-side mirrors of clinic_portal.utils.{national_id,phone}. The server re-validates everything.

export const normalizeDigits = (v) =>
  String(v ?? '')
    .replace(/[٠-٩]/g, (c) => '٠١٢٣٤٥٦٧٨٩'.indexOf(c))
    .replace(/[۰-۹]/g, (c) => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c))
    .replace(/\D/g, '')

export function isValidSaudiId(id) {
  if (!/^[12]\d{9}$/.test(id)) return false
  let total = 0
  for (let i = 0; i < 10; i++) {
    let d = Number(id[i])
    if (i % 2 === 0) {
      d *= 2
      total += Math.floor(d / 10) + (d % 10)
    } else total += d
  }
  return total % 10 === 0
}

export function normalizeMobile(v) {
  const d = String(v ?? '')
    .replace(/[٠-٩]/g, (c) => '٠١٢٣٤٥٦٧٨٩'.indexOf(c))
    .replace(/[\s\-()]/g, '')
  const m = d.match(/^(?:\+?966|00966|0)?(5\d{8})$/)
  return m ? `0${m[1]}` : null
}
