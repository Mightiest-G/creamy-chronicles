/* Creamy Chronicles service worker: installable + offline shell.
   Models/audio live on R2 and are runtime-cached cache-first, so a
   second visit (or an offline relaunch after one online play) works
   without re-downloading ~49 MB of models. */
const VERSION = "creamy-v3";
const SHELL = `${VERSION}-shell`;
const RUNTIME = `${VERSION}-runtime`;
const PRECACHE = [
  "/",
  "/game/ridge.js?v=20261228c-playtest3",
  "/game/meshopt_decoder.module.js",
  "/favicon.svg",
  "/__grok/manifest.webmanifest",
  "/__grok/icon-180.png",
  "/__grok/icon-192.png",
  "/__grok/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL)
      .then((cache) =>
        Promise.allSettled(PRECACHE.map((url) => cache.add(url))),
      )
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key.startsWith("creamy-") && !key.startsWith(VERSION))
            .map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

async function cacheFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  const hit = await cache.match(request, { ignoreSearch: true });
  if (hit) return hit;
  const res = await fetch(request);
  if (res.ok || res.type === "opaque") {
    cache.put(request, res.clone()).catch(() => {});
  }
  return res;
}

async function networkFirst(request, fallbackUrl) {
  const cache = await caches.open(SHELL);
  try {
    const res = await fetch(request);
    if (res.ok) cache.put(fallbackUrl || request, res.clone()).catch(() => {});
    return res;
  } catch (err) {
    const hit =
      (await cache.match(request, { ignoreSearch: true })) ||
      (fallbackUrl && (await cache.match(fallbackUrl)));
    if (hit) return hit;
    throw err;
  }
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);

  if (request.mode === "navigate") {
    event.respondWith(networkFirst(request, "/"));
    return;
  }
  if (url.origin === self.location.origin) {
    if (
      url.pathname.startsWith("/assets/") ||
      url.pathname.startsWith("/game/") ||
      url.pathname === "/favicon.svg" ||
      /^\/__grok\/icon-\d+\.png$/.test(url.pathname)
    ) {
      event.respondWith(cacheFirst(request, SHELL));
    } else if (url.pathname === "/__grok/manifest.webmanifest") {
      event.respondWith(networkFirst(request));
    }
    return;
  }
  // R2 models + audio: cache-first so offline play works after one load.
  if (url.hostname.endsWith(".r2.dev")) {
    event.respondWith(cacheFirst(request, RUNTIME));
  }
});
