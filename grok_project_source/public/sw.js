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
   and follows one level of chunk references inside those scripts.

   Tenth playtest fix: precaching used to be allSettled-and-hope — a
   flaky install still activated, pruned the previous good shell and
   runtime, and left offline play broken until the next deploy. Now
   the critical shell (document, ridge with its bundled meshopt
   decoder, hashed bundles and
   their chunks) must precache completely or install FAILS, so the
   old worker keeps serving and the update retries next visit; only
   a verified shell ever prunes its predecessor. The audio runtime
   cache is stable across deploys (creamy-runtime-v1, exact versioned
   URLs) instead of being deleted and re-downloaded every release,
   and the newest old runtime is kept one generation so pre-versioning
   audio entries can migrate instead of re-downloading. */
const VERSION = "creamy-v18-3ed3e4b2";
const SHELL = `${VERSION}-shell`;
const RUNTIME = "creamy-runtime-v1";
const AUDIO_VERSION = "20261229";
const PRECACHE = [
  "/",
  "/game/ridge.js?v=20261230-3ed3e4b2",
  "/favicon.svg",
  "/__grok/manifest.webmanifest",
  "/__grok/icon-180.png",
  "/__grok/icon-192.png",
  "/__grok/icon-512.png",
];
// Everything except the icons/manifest is critical: without it the
// offline shell cannot boot, so a miss must fail the install.
const CRITICAL = new Set(PRECACHE.filter((u) => !u.startsWith("/__grok/")));
// Round 18: per-class timeouts (Rich round 17 pattern). Navigation
// must reach the cached shell fast on a stalled network; precache
// gets longer; runtime audio/assets longest. Before, only precache
// and navigation were bounded (both 10 s) and a stalled runtime
// fetch hung forever.
const NAV_TIMEOUT_MS = 4000;
const FETCH_TIMEOUT_MS = 10000;
const RUNTIME_TIMEOUT_MS = 30000;
const RUNTIME_CAP = 96;

function timeoutSignal(ms = FETCH_TIMEOUT_MS) {
  return typeof AbortSignal !== "undefined" && AbortSignal.timeout
    ? AbortSignal.timeout(ms)
    : undefined;
}

/* Round 18 retry: one transient failure (network drop, timeout, 5xx
   from a deploy flipping) used to fail the whole fail-closed install,
   so a first visit on flaky signal got no offline shell until the
   next visit. Retry once after a short pause; a 4xx is a broken
   deploy and still fails fast. Install stays fail-closed overall. */
async function fetchRetry(url, init = {}) {
  let lastErr;
  for (let attempt = 1; attempt <= 2; attempt++) {
    try {
      const res = await fetch(url, { ...init, signal: timeoutSignal() });
      if (res.ok || res.status < 500 || attempt === 2) return res;
      lastErr = new Error(`precache ${url}: ${res.status}`);
    } catch (err) {
      lastErr =
        err && (err.name === "AbortError" || err.name === "TimeoutError")
          ? new Error(`precache ${url}: timed out`)
          : err;
      if (attempt === 2) throw lastErr;
    }
    await new Promise((r) => setTimeout(r, 600));
  }
  throw lastErr;
}

async function precacheOne(cache, url) {
  const res = await fetchRetry(url, {
    credentials: "same-origin",
    cache: "reload",
  });
  if (!res.ok) throw new Error(`precache ${url}: ${res.status}`);
  await cache.put(url, res);
}

async function precacheShell(cache) {
  const critical = [...CRITICAL].filter((u) => u !== "/");
  const optional = PRECACHE.filter((u) => !CRITICAL.has(u));
  // Optional entries (icons, manifest) may fail without sinking install.
  await Promise.allSettled(optional.map((url) => precacheOne(cache, url)));
  // Critical entries: any failure throws and the old worker survives.
  await Promise.all(critical.map((url) => precacheOne(cache, url)));
  // Hashed bundle/CSS names change every build; discover them from the
  // document the server actually serves, not a baked-in list.
  const res = await fetchRetry("/", {
    credentials: "same-origin",
    cache: "reload",
  });
  if (!res.ok) throw new Error(`precache /: ${res.status}`);
  const copy = res.clone();
  const html = await res.text();
  await cache.put("/", copy);
  const urls = new Set();
  for (const m of html.matchAll(/(?:src|href)="(\/assets\/[^"]+)"/g)) {
    urls.add(m[1]);
  }
  if (!urls.size) throw new Error("precache: no hashed assets in document");
  await Promise.all([...urls].map((url) => precacheOne(cache, url)));
  // Route chunks are referenced from inside the entry bundle, not the
  // HTML; follow those references so the offline shell can boot.
  // Round 18: follow a second level too — assets referenced only from
  // the route chunk (Rich's Basis transcoder was the cautionary tale)
  // were never precached, so an offline relaunch after a first visit
  // that installed but never runtime-cached them could not boot.
  const known = new Set(urls);
  let frontier = [...urls].filter((u) => u.endsWith(".js"));
  for (let level = 0; level < 2 && frontier.length; level++) {
    const chunks = new Set();
    for (const url of frontier) {
      const jsRes = await fetchRetry(url, { cache: "reload" });
      if (!jsRes.ok) throw new Error(`precache chunk scan ${url}: ${jsRes.status}`);
      const js = await jsRes.text();
      // Round 15: only quoted asset references are real chunks; a bare
      // assets/... string in code or copy used to 404 and fail every
      // install closed forever.
      for (const m of js.matchAll(/["'`](?:\.?\/|\/)assets\/([\w.-]+\.(?:js|css|wasm))["'`]/g)) {
        const chunk = `/assets/${m[1]}`;
        if (!known.has(chunk)) chunks.add(chunk);
      }
      // Route chunks load via import(`./routes-<hash>.js`) relative to
      // /assets/; follow those too so offline boot does not depend on
      // the HTML modulepreload list alone.
      for (const m of js.matchAll(/import\(\s*["'`](?:\.\/)?([\w.-]+\.js)["'`]\s*\)/g)) {
        const chunk = `/assets/${m[1]}`;
        if (!known.has(chunk)) chunks.add(chunk);
      }
    }
    await Promise.all([...chunks].map((url) => precacheOne(cache, url)));
    for (const c of chunks) known.add(c);
    frontier = [...chunks].filter((u) => u.endsWith(".js"));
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

/* Bounded runtime: oldest entries go first, but current-version audio
   is never pruned, and pruning itself can never break activation. */
async function pruneRuntime() {
  try {
    const cache = await caches.open(RUNTIME);
    if (!cache.keys) return;
    const keys = await cache.keys();
    const excess = keys.length - RUNTIME_CAP;
    if (excess <= 0) return;
    let removed = 0;
    for (const req of keys) {
      if (removed >= excess) break;
      const url = typeof req === "string" ? req : req.url;
      if (url.includes(`?v=${AUDIO_VERSION}`)) continue;
      if (await cache.delete(req)) removed++;
    }
  } catch {
    // A failed prune leaves a bigger cache, never a broken worker.
  }
}

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => {
        // Keep the newest old runtime one generation: it holds the
        // pre-versioning audio entries the fetch handler migrates.
        const oldRuntimes = keys.filter((k) => /^creamy-v\d+.*-runtime$/.test(k));
        const keepRuntime = oldRuntimes[oldRuntimes.length - 1];
        return Promise.all(
          keys
            // Only old shell generations and superseded runtimes. The
            // game's own creamy-models-v2 cache and the stable audio
            // runtime must survive activation, or every deploy would
            // re-download the models and the soundtrack.
            .filter(
              (key) =>
                (/^creamy-v\d+.*-shell$/.test(key) && key !== SHELL) ||
                (/^creamy-v\d+.*-runtime$/.test(key) && key !== keepRuntime),
            )
            .map((key) => caches.delete(key)),
        );
      })
      .then(pruneRuntime)
      .then(() => self.clients.claim()),
  );
});

/* Find a cached copy in the stable runtime, or in a kept old runtime
   (pre-versioning audio migration). Returns the response or null. */
async function findCached(url) {
  const runtime = await caches.open(RUNTIME);
  const hit = await runtime.match(url);
  if (hit) return hit;
  try {
    const keys = await caches.keys();
    for (const key of keys) {
      if (!/^creamy-v\d+.*-runtime$/.test(key)) continue;
      const old = await caches.open(key);
      const found = await old.match(url);
      if (found) return found;
    }
  } catch {
    // Migration is best-effort; a miss just falls through to network.
  }
  return null;
}

function unversioned(url) {
  const u = new URL(url);
  u.searchParams.delete("v");
  return u.href;
}

async function cacheFirst(request, cacheName) {
  const cache = await caches.open(cacheName);
  const hit = await cache.match(request);
  if (hit) return hit;
  // Versioned audio: reuse the pre-versioning entry once, then store
  // it under the versioned URL so future bumps are exact.
  if (cacheName === RUNTIME) {
    const migrated =
      (await findCached(request.url)) ||
      (request.url.includes(".mp3?v=")
        ? await findCached(unversioned(request.url))
        : null);
    if (migrated) {
      cache.put(request, migrated.clone()).catch(() => {});
      return migrated;
    }
  }
  let res;
  try {
    res = await fetch(request, { signal: timeoutSignal(RUNTIME_TIMEOUT_MS) });
  } catch {
    // Aborted (navigation away, timeout) or offline with nothing
    // cached: answer 503 instead of rejecting respondWith with a
    // bare AbortError the page cannot act on.
    return new Response("Offline and not downloaded yet.", {
      status: 503,
      headers: { "Content-Type": "text/plain" },
    });
  }
  // Round 18: loadRidge retry variants (&retry=N) are cache-busters;
  // storing them polluted the shell with duplicate ridge copies that
  // activation pruning never reclaimed. Only canonical URLs are stored.
  if ((res.ok || res.type === "opaque") && !/[?&]retry=/.test(request.url)) {
    cache
      .put(request, res.clone())
      .then(() => (cacheName === RUNTIME ? pruneRuntime() : undefined))
      .catch(() => {});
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
    // Exact entry in a kept old runtime, or the pre-versioning entry
    // for a versioned URL: reuse it and store under the asked URL.
    full =
      (await findCached(request.url)) ||
      (request.url.includes(".mp3?v=")
        ? await findCached(unversioned(request.url))
        : null);
    if (full) cache.put(request.url, full.clone()).catch(() => {});
  }
  if (!full) {
    let res;
    try {
      res = await fetch(request.url, { signal: timeoutSignal(RUNTIME_TIMEOUT_MS) });
    } catch {
      return new Response("Offline and not downloaded yet.", {
        status: 503,
        headers: { "Content-Type": "text/plain" },
      });
    }
    if (!res.ok) return res;
    cache
      .put(request.url, res.clone())
      .then(() => (cacheName === RUNTIME ? pruneRuntime() : undefined))
      .catch(() => {});
    full = res;
  }
  const buf = await full.clone().arrayBuffer();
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
    // Round 15: a hanging navigation (captive portal, dead radio) never
    // reached the offline fallback; bound it like precache fetches.
    const res = await fetch(request, { signal: timeoutSignal(NAV_TIMEOUT_MS) });
    if (res.ok) cache.put(fallbackUrl || request, res.clone()).catch(() => {});
    return res;
  } catch (err) {
    const hit =
      (await cache.match(request)) ||
      (fallbackUrl && (await cache.match(fallbackUrl)));
    if (hit) return hit;
    // Round 18: nothing cached and the bounded fetch timed out — the
    // network may merely be slow, so retry once untimed before
    // declaring offline (first visit on a slow link got a 503 page
    // instead of the game).
    try {
      return await fetch(request);
    } catch {
      // fall through to the offline answer
    }
    // Nothing cached and the network aborted/failed: a plain offline
    // answer beats rejecting the navigation with AbortError.
    return new Response(
      "<!doctype html><title>Creamy Chronicles offline</title><p>You are offline and the game has not downloaded yet. Reconnect and reload.</p>",
      { status: 503, headers: { "Content-Type": "text/html" } },
    );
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
