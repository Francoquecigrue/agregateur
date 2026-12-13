// Service worker minimal : rend le site installable et lisible hors connexion
// (dernière version consultée). Toujours le réseau d'abord, le cache en secours.
const CACHE = "actualites-v1";

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(["./", "./icone-192.png"])));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))));
  self.clients.claim();
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return; // images des médias : pas de cache
  e.respondWith(
    fetch(e.request)
      .then((r) => {
        if (r.ok) {
          const copie = r.clone();
          const cle = url.pathname.endsWith("data.json") ? "./data.json" : e.request;
          caches.open(CACHE).then((c) => c.put(cle, copie));
        }
        return r;
      })
      .catch(() => caches.match(url.pathname.endsWith("data.json") ? "./data.json" : e.request)
        .then((r) => r || caches.match("./")))
  );
});
