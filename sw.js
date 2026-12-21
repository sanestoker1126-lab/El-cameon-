// Service worker mínimo: habilita el registro PWA, pero no cachea
// archivos durante el desarrollo para evitar versiones mezcladas.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.map(k => caches.delete(k))))
      .catch(() => {})
      .then(() => self.clients.claim())
  );
});
