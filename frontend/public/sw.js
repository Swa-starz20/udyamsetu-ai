const cacheName = 'udyamsetu-shell-v1'
const shell = '/'

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(cacheName)
    const page = await fetch(shell, { cache: 'reload' })
    if (!page.ok) throw new Error('App shell is unavailable')
    const html = await page.clone().text()
    const assets = [...html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)].map(match => match[1])
    if (!assets.length) throw new Error('Offline shell requires the production build')
    await cache.put(shell, page)
    await cache.addAll([...new Set(assets), '/manifest.webmanifest', '/app-192.png', '/app-512.png'])
    await self.skipWaiting()
  })())
})

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const names = await caches.keys()
    await Promise.all(names.filter(name => name.startsWith('udyamsetu-shell-') && name !== cacheName)
      .map(name => caches.delete(name)))
    await self.clients.claim()
  })())
})

self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  if (url.origin !== self.location.origin || request.method !== 'GET' ||
      /^\/(api|health)(\/|$)/.test(url.pathname)) return
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).catch(async () => (await caches.match(shell)) || Response.error()))
  } else if (url.pathname.startsWith('/assets/')) {
    event.respondWith((async () => {
      const hit = await caches.match(request)
      if (hit) return hit
      const result = await fetch(request)
      if (result.ok) await (await caches.open(cacheName)).put(request, result.clone())
      return result
    })())
  }
})
