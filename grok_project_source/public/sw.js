/* Creamy Chronicles service worker: installable + offline shell.
   Audio lives on R2 and is runtime-cached cache-first here; models are
   cached once by the page loader (creamy-models-v2), not duplicated in
   this worker's runtime cache, so a second visit (or an offline
   relaunch after one online play) works without re-downloading ~49 MB
   of models or storing them twice.

   Fifth playtest fix: the cache name carries the ridge.js content
   hash and every match is exact including the query string, so bumping
   ?v=<hash> can never be answered by the previous ridge from a
   fixed-name cache. Activation prunes every older generation.

   Fourth playtest fix: the first visit loads the hashed /assets/*
   bundle + CSS before this worker controls the page, so runtime
   caching alone left an offline relaunch with cached HTML pointing
   at bundles that were never cached (blank page). Install now
   fetches the document, precaches every hashed asset it references,
   and follows one level of chunk references inside those scripts. */
const VERSION = "creamy-v9-816bd92f";
const SHELL = `${VERSION}-shell`;
const RUNTIME = `${VERSION}-runtime`;
const PRECACHE = [
  "/",
  "/game/ridge.js?v=20261229-816bd92f",
  "/game/meshopt_decoder.module.js",
  "/favicon.svg",
  "/__grok/manifest.webmanifest",
  "/__grok/icon-180.png",
  "/__grok/icon-192.png",
  "/__grok/icon-512.png",
];

async function precacheShell(cache) {
  await Promise.allSettled(
    PRECACHE.map((url) => cache.add(new Request(url, { cache: "reload" }))),
  );
  // Hashed bundle/CSS names change every build; discover them from the
  // document the server actually serves, not a baked-in list.
  try {
    const res = await fetch("/", { credentials: "same-origin", cache: "reload" });
    if (!res.ok) return;
    const copy = res.clone();
    const html = await res.text();
    await cache.put("/", copy).catch(() => {});
    const urls = new Set();
    for (const m of html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)) {
      urls.add(m[1]);
    }
    await Promise.allSettled(
      [...urls].map((url) => cache.add(new Request(url, { cache: "reload" }))),
    );
    // Route chunks are referenced from inside the entry bundle, not the
    // HTML; follow those references so the offline shell can boot.
    const chunks = new Set();
    for (const url of urls) {
      if (!url.endsWith(".js")) continue;
      try {
        const js = await (await fetch(url, { cache: "reload" })).text();
        for (const m of js.matchAll(/assets\/[\w.-]+\.(?:js|css)/g)) {
          const chunk = `/${m[0]}`;
          if (!urls.has(chunk)) chunks.add(chunk);
        }
      } catch {
        // One unreadable bundle must not sink the whole install.
      }
    }
    await Promise.allSettled(
      [...chunks].map((url) => cache.add(new Request(url, { cache: "reload" }))),
    );
  } catch {
    // Offline install attempt: the static precache above is the floor.
  }
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL)
      .then(precacheShell)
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
            // Only old shell/runtime generations. The game's own
            // creamy-models-v2 cache must survive activation, or every
            // deploy would re-download the models.
            .filter(
              (key) =>
                /^creamy-v\d+.*-(shell|runtime)$/.test(key) &&
                key !== SHELL &&
                key !== RUNTIME,
            )
            .map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  );
});

async function cacheFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  const hit = await cache.match(request);
  if (hit) return hit;
  const res = await fetch(request);
  if (res.ok || res.type === "opaque") {
    cache.put(request, res.clone()).catch(() => {});
  }
  return res;
}

/* Media elements ask for byte ranges. Answer them from the full cached
   copy (fetching and caching the whole file first when needed) so
   audio keeps working offline instead of bypassing the cache. */
async function rangeFromCache(request, cacheName) {
  const cache = await caches.open(cacheName);
  let full = await cache.match(request.url);
  if (!full) {
    const res = await fetch(request.url);
    if (!res.ok) return res;
    cache.put(request.url, res.clone()).catch(() => {});
    full = res;
  }
  const buf = await full.arrayBuffer();
  const m = /^bytes=(\d*)-(\d*)$/.exec(request.headers.get("range") || "");
  if (!m) {
    return new Response(buf, {
      status: 200,
      headers: {
        "Content-Type": full.headers.get("Content-Type") || "application/octet-stream",
        "Accept-Ranges": "bytes",
        "Content-Length": String(buf.byteLength),
      },
    });
  }
  let start = m[1] === "" ? Math.max(0, buf.byteLength - Number(m[2] || 0)) : Number(m[1]);
  let end = m[1] === "" || m[2] === "" ? buf.byteLength - 1 : Math.min(Number(m[2]), buf.byteLength - 1);
  if (start > end || start >= buf.byteLength) {
    return new Response(null, {
      status: 416,
      headers: { "Content-Range": `bytes */${buf.byteLength}` },
    });
  }
  const slice = buf.slice(start, end + 1);
  return new Response(slice, {
    status: 206,
    headers: {
      "Content-Type": full.headers.get("Content-Type") || "application/octet-stream",
      "Accept-Ranges": "bytes",
      "Content-Range": `bytes ${start}-${end}/${buf.byteLength}`,
      "Content-Length": String(slice.byteLength),
    },
  });
}

async function networkFirst(request, fallbackUrl) {
  const cache = await caches.open(SHELL);
  try {
    const res = await fetch(request);
    if (res.ok) cache.put(fallbackUrl || request, res.clone()).catch(() => {});
    return res;
  } catch (err) {
    const hit =
      (await cache.match(request)) ||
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
  if (request.headers.get("range")) {
    if (url.hostname.endsWith(".r2.dev") && !url.pathname.endsWith(".glb")) {
      event.respondWith(rangeFromCache(request, RUNTIME));
    }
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
  // R2 audio: cache-first so offline play works after one load.
  // Models (.glb) are NOT cached here (seventh playtest fix): the page
  // loader already stores them in its own creamy-models-v2 cache, and the
  // worker caching the same fetch response doubled ~49 MB of model
  // storage on the device. One owner: the page cache.
  if (url.hostname.endsWith(".r2.dev")) {
    if (url.pathname.endsWith(".glb")) return;
    event.respondWith(cacheFirst(request, RUNTIME));
    return;
  }
  if (url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com") {
    event.respondWith(cacheFirst(request, RUNTIME));
  }
});
