// Service worker piano2score (comme flair) : /assets/* en cache (empreintes immuables), réseau d'abord pour
// les pages (repli hors ligne sur la dernière page vue), JAMAIS /api/*.
const CACHE = 'p2s-v1'

self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  )
})

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return
  if (url.pathname.startsWith('/assets/')) {
    e.respondWith(
      caches.open(CACHE).then(async (c) => {
        const hit = await c.match(e.request)
        if (hit) return hit
        const res = await fetch(e.request)
        if (res.ok) c.put(e.request, res.clone())
        return res
      }),
    )
  } else if (e.request.mode === 'navigate') {
    e.respondWith(
      fetch(e.request)
        .then((res) => {
          // HTML seulement : ouvrir /favicon.svg directement ne doit pas remplacer la page hors ligne.
          if (res.ok && (res.headers.get('content-type') || '').startsWith('text/html')) {
            const copy = res.clone() // cloner avant que le navigateur ne lise le corps
            caches.open(CACHE).then((c) => c.put('/index.html', copy))
          }
          return res
        })
        .catch(() => caches.match('/index.html').then((r) => r || Response.error())),
    )
  }
})
