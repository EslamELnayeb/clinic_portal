import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'
import { VitePWA } from 'vite-plugin-pwa'

const ASSET_BASE = '/assets/clinic_portal/frontend/'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // yarn dev: proxy the API to a running site, e.g. BACKEND=https://clinic-staging.syncorehq.com
  const backend = env.BACKEND || 'http://127.0.0.1:8002'

  return {
    plugins: [
      vue(),
      VitePWA({
        // Registered manually in main.js from /api/method/clinic_portal.api.pwa.service_worker
        injectRegister: null,
        registerType: 'autoUpdate',
        filename: 'sw.js',
        // Served by /api/method/clinic_portal.api.pwa.manifest (correct MIME, names from settings).
        manifest: false,
        workbox: {
          // The worker is served from /api/method/..., so precache URLs must be absolute
          // and the Workbox runtime must be inlined (no relative importScripts).
          inlineWorkboxRuntime: true,
          modifyURLPrefix: { '': ASSET_BASE },
          globPatterns: ['**/*.{js,css,png,svg,webp,woff2}', 'offline.html'],
          navigateFallback: null,
          cleanupOutdatedCaches: true,
          runtimeCaching: [
            {
              // Patient data is never cached: API is network-only.
              urlPattern: ({ url }) => url.pathname.startsWith('/api/'),
              handler: 'NetworkOnly',
            },
            {
              // The HTML shell carries a session CSRF token: never cache it; offline page instead.
              urlPattern: ({ request }) => request.mode === 'navigate',
              handler: 'NetworkOnly',
              options: { precacheFallback: { fallbackURL: `${ASSET_BASE}offline.html` } },
            },
            {
              urlPattern: ({ url }) => url.origin.includes('fonts.g'),
              handler: 'StaleWhileRevalidate',
              options: { cacheName: 'fonts', expiration: { maxEntries: 20 } },
            },
          ],
        },
      }),
    ],
    resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
    build: {
      outDir: '../clinic_portal/public/frontend',
      emptyOutDir: true,
      target: 'es2020',
    },
    server: {
      port: 8080,
      proxy: {
        '^/(api|assets|files|private|login)': { target: backend, changeOrigin: true, secure: false },
        '/socket.io': { target: backend, ws: true, changeOrigin: true, secure: false },
      },
    },
  }
})
