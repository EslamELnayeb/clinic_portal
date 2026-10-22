import io from 'socket.io-client'
import { ref } from 'vue'
import { getBoot } from './api'

// Frappe 13 socket.io (server v2, default namespace): every client with a sid cookie (guests included)
// joins the site room; logged-in users also get their personal room. Behind nginx /socket.io is proxied
// on the same origin; on a dev port it is served from socketio_port. Same logic as the desk client.
export const connected = ref(false)
let socket = null

export function getSocket() {
  if (socket) return socket
  const boot = getBoot() || {}
  const { protocol, hostname, port, origin } = window.location
  const host = port ? `${protocol}//${hostname}:${boot.socketio_port || 9000}` : origin
  socket = io(host, {
    secure: protocol === 'https:',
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
