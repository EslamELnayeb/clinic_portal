import { createRouter, createWebHistory } from 'vue-router'
import { useSession } from '@/stores/session'

const routes = [
  { path: '/', name: 'home', component: () => import('@/pages/Dashboard.vue'), meta: { auth: true } },
  { path: '/login', name: 'login', component: () => import('@/pages/Login.vue'), meta: { guest: true, layout: 'auth' } },
  { path: '/register', name: 'register', component: () => import('@/pages/Register.vue'), meta: { guest: true, layout: 'auth' } },
  { path: '/forgot-password', name: 'forgot-password', component: () => import('@/pages/ForgotPassword.vue'), meta: { guest: true, layout: 'auth' } },
  // Not `guest`: a link from the email must work even on a device that is still signed in (the reset signs it out).
  { path: '/reset-password', name: 'reset-password', component: () => import('@/pages/ResetPassword.vue'), meta: { layout: 'auth' } },
  { path: '/book', name: 'book', component: () => import('@/pages/Book.vue'), meta: { auth: 'patient', needsProfile: true } },
  { path: '/appointments', name: 'appointments', component: () => import('@/pages/Appointments.vue'), meta: { auth: 'patient' } },
  { path: '/profile', name: 'profile', component: () => import('@/pages/Profile.vue'), meta: { auth: 'patient' } },
  { path: '/doctor/today', name: 'doctor', component: () => import('@/pages/DoctorDay.vue'), meta: { auth: 'doctor' } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory('/portal/'),
  routes,
  scrollBehavior: (to, from, saved) => saved || { top: 0 },
})

router.beforeEach(async (to) => {
  const session = useSession()
  if (!session.loaded) {
    try {
      await session.init()
    } catch {
      session.apply(null) // offline / server down: treat as signed out; the login page shows the error on submit
    }
  }
  // The portal opens on the login page: nothing else is visible before authentication.
  if (to.meta.auth && !session.loggedIn) {
    return { name: 'login', query: to.fullPath !== '/' ? { redirect: to.fullPath } : {} }
  }
  if (to.meta.guest && session.loggedIn) return safeRedirect(to.query.redirect) || homeFor(session)
  if (to.name === 'home' && session.isDoctor && !session.isPatient) return { name: 'doctor' }
  if (to.meta.auth === 'patient' && !session.isPatient) return session.isDoctor ? { name: 'doctor' } : { name: 'login' }
  if (to.meta.auth === 'doctor' && !session.isDoctor) return { name: 'home' }
  if (to.meta.needsProfile && session.profileMissing.length) return { name: 'profile', query: { next: to.fullPath } }
})

// After a deploy the old code chunks are gone: an open (or installed) app that navigates to a page it
// hasn't loaded yet gets a failed dynamic import. Reload once into the new version instead of a blank page.
router.onError((err, to) => {
  if (!/dynamically imported module|Importing a module script failed|Loading chunk|error loading dynamically/i.test(err?.message || '')) return
  const KEY = 'cp_chunk_reload'
  try {
    if (sessionStorage.getItem(KEY) === to.fullPath) return
    sessionStorage.setItem(KEY, to.fullPath)
  } catch { /* private mode: still reload once */ }
  window.location.assign(router.resolve(to).href)
})
router.afterEach(() => { try { sessionStorage.removeItem('cp_chunk_reload') } catch { /* ignore */ } })

export function safeRedirect(r) {
  return typeof r === 'string' && r.startsWith('/') && !r.startsWith('//') ? r : null
}
export function homeFor(session) {
  return session.isDoctor && !session.isPatient ? { name: 'doctor' } : { name: 'home' }
}

export default router
