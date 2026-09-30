import { reactive } from 'vue'

// Thin reactive wrapper around window.TwoCareTheme (theme.js, loaded in <head> and shared with the
// public website). Falls back to the device setting if the script failed to load.
const T = window.TwoCareTheme
const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
const state = reactive({ mode: T?.mode() || 'system', theme: T?.theme() || 'light' })
window.addEventListener('twocare:theme', (e) => Object.assign(state, e.detail))

function animate(fn) {
  if (reduce) return fn()
  const root = document.documentElement
  root.classList.add('theme-anim')
  fn()
  setTimeout(() => root.classList.remove('theme-anim'), 450)
}

export function useTheme() {
  const set = (mode) => T && animate(() => T.set(mode))
  const toggle = () => T && animate(() => T.toggle())
  return { state, set, toggle, available: !!T }
}
