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
const VERSION = "creamy-v24-4c4b6a37";
const SHELL = `${VERSION}-shell`;
const RUNTIME = "creamy-runtime-v1";
const AUDIO_VERSION = "20261229";
const PRECACHE = [
  "/",
  "/game/ridge.js?v=20261231-4c4b6a37",
  "/favicon.svg",
  "/__grok/manifest.webmanifest",
  "/__grok/icon-180.png",
  "/__grok/icon-192.png",
  "/__grok/icon-512.png",
];
// Everything except the icons/manifest is critical: without it the
// offline shell cannot boot, so a miss must fail the install.
const CRITICAL = new Set(PRECACHE.filter((u) => !u.startsWith("/__grok/")));
// Round 22: canonical ridge URL derived from PRECACHE (was a second
// hardcoded copy in cacheFirst that a version bump could miss).
const RIDGE_URL = PRECACHE.find((u) => u.startsWith("/game/ridge.js"));
// Round 18: per-class timeouts (Rich round 17 pattern). Navigation
// must reach the cached shell fast on a stalled network; precache
// gets longer; runtime audio/assets longest. Before, only precache
// and navigation were bounded (both 10 s) and a stalled runtime
// fetch hung forever.
const NAV_TIMEOUT_MS = 4000;
const NAV_RETRY_TIMEOUT_MS = 12000;
const FETCH_TIMEOUT_MS = 10000;
// Round 19 audio stall: a total-download deadline aborted slow but
// progressing BGM/SFX mid-file. Runtime fetches now use a stall
// deadline instead — no bytes for this long means dead, however
// long the whole file legitimately takes.
const RUNTIME_STALL_MS = 12000;
// Full soundtrack is ~115 files plus ~60 font subsets; 96/160 could never hold it,
// and current-version entries were exempt so the cap never bound.
const RUNTIME_CAP = 192; // round 22: 160 < ~115 audio + ~60 font subsets, evict-last still lost fonts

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
/* Fetch with a stall deadline: abort only if no chunk arrives for
   RUNTIME_STALL_MS. Returns {res, buf} with the body fully read, or
   {res, buf:null} for opaque/no-body responses the caller streams. */
async function fetchStallGuard(input, init) {
  const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
  let timer = 0;
  const arm = () => {
    if (typeof setTimeout === "undefined") return;
    if (typeof clearTimeout !== "undefined") clearTimeout(timer);
    timer = setTimeout(() => ctrl && ctrl.abort(), RUNTIME_STALL_MS);
  };
  try {
    arm();
    const res = await fetch(input, { ...(init || {}), ...(ctrl ? { signal: ctrl.signal } : {}) });
    if (!res.body || res.type === "opaque") { if (typeof clearTimeout !== "undefined") clearTimeout(timer); return { res, buf: null }; }
    const reader = res.body.getReader();
    const chunks = [];
    let total = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      arm();
      chunks.push(value);
      total += value.byteLength;
    }
    if (typeof clearTimeout !== "undefined") clearTimeout(timer);
    const buf = new Uint8Array(total);
    let off = 0;
    for (const c of chunks) { buf.set(c, off); off += c.byteLength; }
    return { res, buf: buf.buffer };
  } catch (err) {
    if (typeof clearTimeout !== "undefined") clearTimeout(timer);
    throw err;
  }
}

function responseFrom(res, buf) {
  if (buf === null) return res;
  let headers;
  try {
    headers = new Headers(res.headers);
    headers.delete("content-encoding");
    headers.set("Content-Length", String(buf.byteLength));
  } catch {
    headers = res.headers;
  }
  return new Response(buf, { status: res.status, statusText: res.statusText, headers });
}

async function fetchRetry(url, init = {}) {
  // Round 20 precache stall: the 10 s total-download deadline aborted
  // a slow-but-progressing ridge/chunk, the retry hit the same wall,
  // and install failed closed forever on slow links (same flaw round
  // 19 fixed for audio). Stall deadline instead: no bytes for
  // RUNTIME_STALL_MS is dead; a progressing download may take as
  // long as it needs. Returns a buffered Response callers can
  // clone/text/put exactly like a fetch response.
  let lastErr;
  for (let attempt = 1; attempt <= 2; attempt++) {
    try {
      const { res, buf } = await fetchStallGuard(url, init);
      const out = responseFrom(res, buf);
      if (out.ok || out.status < 500 || attempt === 2) return out;
      lastErr = new Error(`precache ${url}: ${out.status}`);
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

async function precacheOne(cache, url, optional = false) {
  // Round 19: optional icons/manifest get one short attempt — the
  // transient retry (2 x 10 s) delayed install activation for files
  // the shell boots fine without.
  const res = optional
    ? await fetch(url, { credentials: "same-origin", cache: "reload", signal: timeoutSignal(NAV_TIMEOUT_MS) })
    : await fetchRetry(url, {
        credentials: "same-origin",
        cache: "reload",
      });
  if (!res.ok) throw new Error(`precache ${url}: ${res.status}`);
  await cache.put(url, res);
}


/* Round 21: resolve a CSS/JS relative asset ref against /assets/.
   Returns absolute /assets/... (query kept) or null for
   data:/external/non-allowlisted refs. */
function resolveAssetRef(ref) {
  if (!ref || /^(?:data:|https?:|\/\/)/i.test(ref)) return null;
  const clean = ref.trim().split("#")[0]; // round 22: chunk.js#hash refs were dropped
  if (!/\.(?:js|css|wasm|woff2|woff|json|png|svg|jpg|jpeg|webp|gif|avif)(?:\?[^#]*)?$/.test(clean)) return null;
  try {
    const u = new URL(clean, "https://shell.invalid/assets/");
    if (!u.pathname.startsWith("/assets/") && !u.pathname.startsWith("/game/")) return null; // round 23: /game/ chunk refs dropped
    return u.pathname + u.search;
  } catch {
    return null;
  }
}

/* Round 21: precache Google Fonts (css + woff2 subsets) into the
   runtime cache at install. Best-effort: failure leaves fallback
   fonts and runtime caching fills in online. */
async function precacheFonts(html) {
  const hrefs = [...html.matchAll(/href=["'](https:\/\/fonts\.googleapis\.com\/[^"']+)["']/g)].map((m) => m[1].replace(/&amp;/g, "&")); // round 23: &amp; never matched browser font request/cache key
  if (!hrefs.length) return;
  const cache = await caches.open(RUNTIME);
  for (const href of hrefs) {
    // Round 22: one font stylesheet failing aborted the rest.
    try {
    const res = await fetch(href, { credentials: "omit", signal: timeoutSignal(FETCH_TIMEOUT_MS) });
    if (!res.ok) continue;
    const css = await res.clone().text();
    await cache.put(href, res);
    const files = [...css.matchAll(/url\(["']?(https:\/\/fonts\.gstatic\.com\/[^"')]+)["']?\)/g)].map((m) => m[1]); // round 22: quoted url("...") missed
    await Promise.allSettled(files.map(async (file) => {
      if (await cache.match(file)) return;
      const fr = await fetch(file, { credentials: "omit", signal: timeoutSignal(FETCH_TIMEOUT_MS) });
      if (fr.ok || fr.type === "opaque") await cache.put(file, fr);
    }));
    } catch { /* best-effort per stylesheet */ }
  }
}

async function precacheShell(cache) {
  const critical = [...CRITICAL].filter((u) => u !== "/");
  const optional = PRECACHE.filter((u) => !CRITICAL.has(u));
  // Optional entries (icons, manifest) may fail without sinking install.
  await Promise.allSettled(optional.map((url) => precacheOne(cache, url, true)));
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
  // Round 21 (loop): HTML scan only matched double-quoted
  // src/href="/assets/..." — single-quoted attrs, srcset entries and
  // query-versioned assets were left out of the offline shell.
  for (const m of html.matchAll(/(?:src|href)=["'](\/assets\/[^"']+)["']/g)) {
    urls.add(m[1]);
  }
  // Round 22: unquoted attrs (src=/assets/x.js) were missed.
  for (const m of html.matchAll(/(?:src|href)=(\/assets\/[^\s>]+)/g)) {
    urls.add(m[1].replace(/\/$/, "")); // round 23: self-closing trailing slash -> precache 404 fail-closed
  }
  for (const m of html.matchAll(/srcset=["']([^"']+)["']/g)) {
    for (const part of m[1].split(",")) {
      const u = part.trim().split(/\s+/)[0];
      if (u && u.startsWith("/assets/")) urls.add(u);
    }
  }
  // Round 21 fonts: Google Fonts css + woff2 were runtime-only, so
  // an install that never fetched every subset relaunched offline
  // in fallback serif. Precache into runtime; optional, attempted.
  await precacheFonts(html).catch(() => {});
  if (!urls.size) throw new Error("precache: no hashed assets in document");
  await Promise.all([...urls].map((url) => precacheOne(cache, url)));
  // Route chunks are referenced from inside the entry bundle, not the
  // HTML; follow those references so the offline shell can boot.
  // Round 18: follow a second level too — assets referenced only from
  // the route chunk (Rich's Basis transcoder was the cautionary tale)
  // were never precached, so an offline relaunch after a first visit
  // that installed but never runtime-cached them could not boot.
  // Round 19: scan the copies just precached instead of refetching
  // every chunk cache:"reload" (double download, and a refetch 5xx
  // failed an install whose shell was already complete), and follow
  // until the frontier empties (bounded at 4 levels) — a third-level
  // chunk was still missed.
  const known = new Set(urls);
  let frontier = [...urls].filter((u) => /\.(?:js|css)(?:\?|$)/.test(u));
  for (let level = 0; level < 8 && frontier.length; level++) {
    const chunks = new Set();
    for (const url of frontier) {
      const jsRes = await cache.match(url);
      if (!jsRes) throw new Error(`precache chunk scan ${url}: not in shell cache`);
      const js = await jsRes.text();
      // Round 15: only quoted asset references are real chunks; a bare
      // assets/... string in code or copy used to 404 and fail every
      // install closed forever.
      for (const m of js.matchAll(/["'`](?:\.?\/|\/)assets\/([\w.@%+-]+\.(?:js|css|wasm|woff2|woff|json|png|svg|jpg|jpeg|webp|gif|avif)(?:\?[^"'`]*)?)["'`]/g)) {
        const chunk = `/assets/${m[1]}`;
        if (!known.has(chunk)) chunks.add(chunk);
      }
      // Round 21 CSS frontier: round 20 followed url(/assets/...)
      // only. Vite/Tailwind also emit relative url(./font.woff2),
      // url(../assets/img.png) and @import "./chunk.css" — those
      // missed the shell and 404'd offline. Resolve relative refs
      // against /assets/ (every scanned file lives there),
      // allowlisted extensions only, data:/http: never followed.
      const relRefs = [];
      for (const m of js.matchAll(/url\(\s*["']?([^"')]+)["']?\s*\)/g)) relRefs.push(m[1]);
      for (const m of js.matchAll(/@import\s+["']([^"']+)["']/g)) relRefs.push(m[1]);
      for (const m of js.matchAll(/import\(\s*["'`]([^"'`]+)["'`]\s*\)/g)) relRefs.push(m[1]);
      for (const ref of relRefs) {
        const chunk = resolveAssetRef(ref);
        if (chunk && !known.has(chunk)) chunks.add(chunk);
      }
    }
    await Promise.all([...chunks].map((url) => precacheOne(cache, url)));
    for (const c of chunks) known.add(c);
    // Round 20: CSS url(...) references (fonts/images) were never
    // followed — frontier was JS-only, so a stylesheet-only asset
    // missed the offline shell. Scan CSS copies too.
    frontier = [...chunks].filter((u) => /\.(?:js|css)(?:\?|$)/.test(u));
  }
  // Round 20: hitting the level cap with frontier left used to
  // activate an incomplete shell and prune the good predecessor.
  // Fail closed instead; the old worker keeps serving.
  if (frontier.length) throw new Error("precache: chunk frontier exceeds scan depth");
}

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(SHELL)
      .then(precacheShell)
      .then(() => self.skipWaiting())
      .catch(async (err) => {
        // Round 19: a failed precache left a partial shell cache
        // behind forever (activation only prunes on a later success).
        // Drop it; the old worker keeps serving, install retries
        // clean next visit. Fail-closed is unchanged.
        await caches.delete(SHELL).catch(() => {});
        throw err;
      }),
  );
});

/* Bounded runtime: oldest entries go first, but current-version audio
   is never pruned, and pruning itself can never break activation. */
let pruneInFlight = null;
let pruneAgain = false;
async function pruneRuntime() {
  // Round 19: prune-on-put fired a full keys() scan per audio file,
  // concurrently. Coalesce: one scan at a time, one rerun if puts
  // landed during it.
  if (pruneInFlight) { pruneAgain = true; return pruneInFlight; }
  pruneInFlight = (async () => {
    try {
      do {
        pruneAgain = false;
        const cache = await caches.open(RUNTIME);
        if (!cache.keys) return;
        const keys = await cache.keys();
        let excess = keys.length - RUNTIME_CAP;
        if (excess <= 0) continue;
        // Stale-version entries first; then oldest current-version
        // entries, so the cap actually bounds the cache (round 18
        // exempted current audio and the cache grew past the cap
        // forever). Cap holds the full soundtrack, so current
        // eviction only bites on true overflow.
        // Round 20: unversioned entries (Google Fonts css/woff2) were
        // classed stale and evicted first on every prune, so offline
        // fonts churned forever. Stale = versioned with an old ?v=.
        const urlOf = (req) => (typeof req === "string" ? req : req.url);
        const stale = keys.filter((req) => /[?&]v=/.test(urlOf(req)) && !urlOf(req).includes(`v=${AUDIO_VERSION}`) && !/fonts\.(?:googleapis|gstatic)\.com/.test(urlOf(req))); // round 23: versioned fonts stale-first defeated evict-last
        // Round 21 font eviction: fonts sit oldest in insertion
        // order inside "current", so first overflow evicted every
        // font before any audio. Fonts evict LAST now.
        const isFont = (req) => /fonts\.(?:googleapis|gstatic)\.com/.test(urlOf(req));
        const current = keys.filter((req) => !stale.includes(req) && !isFont(req));
        const fonts = keys.filter((req) => !stale.includes(req) && isFont(req));
        for (const req of [...stale, ...current, ...fonts]) {
          if (excess <= 0) break;
          if (await cache.delete(req)) excess--;
        }
      } while (pruneAgain);
    } catch {
      // A failed prune leaves a bigger cache, never a broken worker.
    } finally {
      pruneInFlight = null;
    }
  })();
  return pruneInFlight;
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
  let res, buf;
  try {
    // Round 19: stall deadline, not total-download deadline (above).
    ({ res, buf } = await fetchStallGuard(request));
  } catch {
    // Aborted (navigation away, stall) or offline with nothing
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
  // Round 19: same for any query variant of a shell asset (only the
  // versioned ridge URL is canonical with a query).
  const u = new URL(request.url);
  const canonicalShell =
    cacheName !== SHELL ||
    !u.search ||
    u.pathname + u.search === RIDGE_URL;
  if ((res.ok || res.type === "opaque") && canonicalShell && !/[?&]retry=/.test(request.url)) {
    cache
      .put(request, buf === null ? res.clone() : responseFrom(res, buf))
      .then(() => (cacheName === RUNTIME ? pruneRuntime() : undefined))
      .catch(() => {});
    return responseFrom(res, buf);
  }
  return responseFrom(res, buf);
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
    let res, buf;
    try {
      // Round 19: stall deadline — a big BGM on a slow link used to
      // abort at 30 s mid-download and 503 the track.
      ({ res, buf } = await fetchStallGuard(request.url));
    } catch {
      return new Response("Offline and not downloaded yet.", {
        status: 503,
        headers: { "Content-Type": "text/plain" },
      });
    }
    if (!res.ok) return responseFrom(res, buf);
    full = responseFrom(res, buf);
    // Round 20: &retry= cache-busters stored via the range path
    // polluted the runtime cap (cacheFirst already excluded them).
    if (!/[?&]retry=/.test(request.url)) cache
      .put(request.url, full.clone())
      .then(() => (cacheName === RUNTIME ? pruneRuntime() : undefined))
      .catch(() => {});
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
  const cachedShell = async () =>
    (await cache.match(request)) ||
    (fallbackUrl && (await cache.match(fallbackUrl)));
  try {
    // Round 15: a hanging navigation (captive portal, dead radio) never
    // reached the offline fallback; bound it like precache fetches.
    const res = await fetch(request, { signal: timeoutSignal(NAV_TIMEOUT_MS) });
    // Round 19: a 5xx during a deploy flip was served as-is even with
    // a good cached shell sitting there. Server error + cached shell
    // = serve the shell. (4xx stays truthful: a real missing page.)
    if (res.status >= 500) {
      const hit = await cachedShell();
      if (hit) return hit;
    }
    // Only cache real HTML documents as the shell — a redirect to a
    // login/portal page must not overwrite "/" with non-game HTML.
    // Round 20: any HTML navigation (/?install=1, a redirect landing
    // page) overwrote the "/" shell. Only the root document itself,
    // unredirected, may become the cached shell.
    const reqUrl = new URL(request.url);
    const isRootDoc =
      fallbackUrl === "/" && reqUrl.pathname === "/" && !reqUrl.search && !res.redirected;
    if (res.ok && isRootDoc && (res.headers.get("Content-Type") || "").includes("text/html")) {
      cache.put("/", res.clone()).catch(() => {});
    }
    return res;
  } catch (err) {
    const hit = await cachedShell();
    if (hit) return hit;
    // Round 18: nothing cached and the bounded fetch timed out — the
    // network may merely be slow, so retry once before declaring
    // offline (first visit on a slow link got a 503 page instead of
    // the game). Round 19: that retry was UNTIMED, so a truly dead
    // network hung the navigation forever; bound it generously.
    try {
      return await fetch(request, { signal: timeoutSignal(NAV_RETRY_TIMEOUT_MS) });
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
