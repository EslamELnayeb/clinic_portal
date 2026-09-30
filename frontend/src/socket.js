import { io } from 'socket.io-client'
import { ref } from 'vue'
import { getBoot } from './api'

// Frappe socket.io: every client (guests included) joins the "website" room; logged-in users
// also get their personal room. Same URL logic as the CRM app on this bench.
export const connected = ref(false)
let socket = null

export function getSocket() {
  if (socket) return socket
  const boot = getBoot() || {}
  const port = window.location.port ? `:${boot.socketio_port || 9000}` : ''
  const protocol = port ? 'http' : 'https'
  const site = boot.site_name || window.location.hostname
  socket = io(`${protocol}://${window.location.hostname}${port}/${site}`, {
    withCredentials: true,
    reconnectionAttempts: 10,
  })
  socket.on('connect', () => (connected.value = true))
  socket.on('disconnect', () => (connected.value = false))
  return socket
}

/** Subscribe for the lifetime of a component: call inside setup(), returns unsubscribe. */
export function onRealtime(event, handler) {
  const s = getSocket()
  s.on(event, handler)
  return () => s.off(event, handler)
}
