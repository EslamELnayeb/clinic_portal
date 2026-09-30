// Client for /api/method/clinic_portal.api.* — returns `message`, throws ApiError.
//
// Patients never see raw backend errors: only messages the server deliberately wrote for users
// (msgprint / frappe.throw → `_server_messages`, already translated) are shown as-is. Everything
// else (500s, tracebacks, timeouts, HTML error pages) is mapped to a friendly message by `kind`.

export function readBoot() {
  try {
    return JSON.parse(document.getElementById('boot')?.textContent || 'null')
  } catch {
    return null // `yarn dev`: the Jinja placeholder is not rendered
  }
}

let boot = readBoot()
export const getBoot = () => boot
export const setCsrf = (token) => {
  if (token) boot = { ...(boot || {}), csrf_token: token }
}

// kind: 'validation' | 'conflict' | 'auth' | 'forbidden' | 'rate' | 'network' | 'timeout' | 'server'
export class ApiError extends Error {
  constructor(message, { status = 0, excType = '', kind = 'server', userMessage = '' } = {}) {
    super(message)
    this.status = status
    this.excType = excType
    this.kind = kind
    this.userMessage = userMessage // safe to show, already translated by the server
  }
  get isSlotTaken() {
    return this.excType === 'SlotTaken'
  }
  get needsLogin() {
    return this.kind === 'auth'
  }
}

const stripHtml = (s) => String(s || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim()

function serverMessages(data) {
  if (!data?._server_messages) return ''
  try {
    return JSON.parse(data._server_messages)
      .map((m) => {
        try {
          return JSON.parse(m).message
        } catch {
          return m
        }
      })
      .map(stripHtml)
      .filter(Boolean)
      .join('\n')
  } catch {
    return ''
  }
}

function toError(status, data) {
  const excType = data?.exc_type || ''
  const userMessage = status < 500 ? serverMessages(data) : ''
  let kind = 'server'
  if (status === 429 || excType === 'RateLimitExceededError') kind = 'rate'
  else if (status === 401 || /CSRFTokenError|SessionExpired|SessionStopped/.test(excType)) kind = 'auth'
  else if (status === 403) kind = 'forbidden'
  else if (status === 409) kind = 'conflict'
  else if (status >= 400 && status < 500) kind = 'validation'
  return new ApiError(`${status} ${excType}`, { status, excType, kind, userMessage })
}

const TIMEOUT_MS = 20000

export async function call(method, params = {}, { post = false, full = false, signal } = {}) {
  const url = full ? `/api/method/${method}` : `/api/method/clinic_portal.api.${method}`
  const ctrl = new AbortController()
  let timedOut = false // not signal.reason: missing on older Safari
  const timer = setTimeout(() => ((timedOut = true), ctrl.abort()), TIMEOUT_MS)
  signal?.addEventListener('abort', () => ctrl.abort())
  let res
  try {
    const opts = { credentials: 'same-origin', signal: ctrl.signal, headers: { Accept: 'application/json' } }
    if (post) {
      res = await fetch(url, {
        ...opts,
        method: 'POST',
        headers: { ...opts.headers, 'Content-Type': 'application/json', 'X-Frappe-CSRF-Token': boot?.csrf_token || '' },
        body: JSON.stringify(params),
      })
    } else {
      const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== null && v !== undefined && v !== ''))
      const qs = q.toString() // not q.size: missing on older iOS Safari
      res = await fetch(qs ? `${url}?${qs}` : url, opts)
    }
  } catch (e) {
    throw new ApiError(String(e), { kind: timedOut ? 'timeout' : 'network' })
  } finally {
    clearTimeout(timer)
  }
  let data = null
  try {
    data = await res.json()
  } catch {
    /* HTML error page or empty body */
  }
  if (!res.ok) {
    const err = toError(res.status, data)
    // Frappe answers 403 (not 401) when a guest calls a login-only method, i.e. the session expired.
    if (err.kind === 'forbidden' && !method.startsWith('auth.') && !(await stillSignedIn())) err.kind = 'auth'
    if (err.kind === 'auth') window.dispatchEvent(new CustomEvent('portal:auth-required'))
    throw err
  }
  if (data === null) throw new ApiError('invalid json', { status: res.status, kind: 'server' })
  return data.message
}

async function stillSignedIn() {
  try {
    const r = await fetch('/api/method/clinic_portal.api.auth.session_info', { credentials: 'same-origin', headers: { Accept: 'application/json' } })
    return !!(await r.json())?.message?.user
  } catch {
    return true // can't tell — keep the original error
  }
}
