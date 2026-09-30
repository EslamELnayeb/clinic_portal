import { t } from './i18n'
import { todayISO } from './format'

/** Validation rules for the patient details form (mirror registration._clean_profile). */
export function profileRules(options) {
  const today = todayISO()
  return {
    full_name: (v) => (!v?.trim() ? t('v_required') : v.trim().length < 3 || /[0-9<>{}]/.test(v) ? t('v_name') : ''),
    gender: (v) => (!v ? t('v_required') : ''),
    date_of_birth: (v) => (!v ? t('v_required') : v > today || v < '1900-01-01' ? t('v_dob') : ''),
    city: (v) => (!v ? t('v_required') : options?.cities && !options.cities.includes(v) ? t('v_list') : ''),
    district: (v) => (!v ? t('v_required') : options?.districts && !options.districts.includes(v) ? t('v_list') : ''),
    email: (v) => (v && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? t('v_email') : ''),
  }
}
