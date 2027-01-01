// Tenth playtest fixes (Gabriel loop, 2026-12-29): SW flaky-prune
// guard, all models/audio versioned with cache migration, ridge chunk
// retry, focus-visible, chunk timeout + monotonic progress, and the
// lows (focus, kit SR, log, HUD clamps, save/audio tamper, patches doc).
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import vm from "node:vm";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const sw = read("../public/sw.js");
const load = read("../src/load-ridge.ts");
const styles = read("../src/styles.css");
const patches = read("./ridge-patches.md");

test("SW/load hash matches ridge.js, creamy-v22", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v22-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261231-${h}`));
});

test("every model and audio URL is versioned; migration spares Maya", () => {
  assert.equal(ridge.match(/\.glb\?v=20261229/g).length, 4);
  assert.doesNotMatch(ridge, /maya-head-20261228/);
  assert.match(ridge, /audio\/sfx\/`\+name\+`\.mp3\?v=20261229/);
  assert.match(ridge, /audio\/sfx\/`\+e\+`\.mp3\?v=20261229/);
  assert.match(ridge, /audio\/bgm\/`\+e\+`\.mp3\?v=20261229/);
  assert.match(ridge, /audio\/sfx\/`\+t\+`\.mp3\?v=20261229/);
  // Pre-versioning model entries migrate under the versioned key,
  // except Maya's possible old head.
  assert.match(ridge, /!e\.includes\(`maya`\)/);
  assert.match(ridge, /migrated=!1/);
  assert.match(sw, /const RUNTIME = "creamy-runtime-v1"/);
  assert.match(sw, /findCached\(unversioned\(request\.url\)\)/);
});

test("flaky precache fails install instead of pruning the good shell", async () => {
  const handlers = {};
  const stores = new Map();
  const cacheFor = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const map = stores.get(name);
    return {
      put: async (req, res) => map.set(typeof req === "string" ? req : req.url, res),
      match: async (req) => map.get(typeof req === "string" ? req : req.url),
      keys: async () => [...map.keys()].map((url) => ({ url })),
      delete: async (req) => map.delete(typeof req === "string" ? req : req.url),
    };
  };
  const self = {
    location: { origin: "https://creamy.example" },
    addEventListener: (type, fn) => (handlers[type] = fn),
    skipWaiting: async () => { throw new Error("must not skipWaiting on flaky install"); },
    clients: { claim: async () => {} },
  };
  const caches = {
    open: async (name) => cacheFor(name),
    keys: async () => [...stores.keys()],
    delete: async (name) => stores.delete(name),
  };
  // Ridge fetch flakes (500): install must reject, old shell untouched.
  const fetchStub = async (input) => {
    const url = typeof input === "string" ? input : input.url;
    if (url.includes("ridge.js")) return new Response("nope", { status: 500 });
    return new Response('<script src="/assets/index-AAA.js"></script>', { status: 200 });
  };
  vm.runInNewContext(sw, { self, caches, fetch: fetchStub, URL, Response, Request, console, setTimeout });
  stores.set("creamy-v9-old-shell", new Map());
  let installed;
  handlers.install({ waitUntil: (p) => (installed = p) });
  await assert.rejects(installed, /precache/);
  assert.ok(stores.has("creamy-v9-old-shell"), "previous shell not pruned");
});

test("ridge chunk retries with timeout, backoff and HUD status", () => {
  assert.match(load, /const ATTEMPTS = 3/);
  assert.match(load, /ATTEMPT_TIMEOUT_MS = 20000/);
  assert.match(load, /&retry=\$\{attempt\}/);
  assert.match(load, /onRetry\?\.\(attempt, ATTEMPTS\)/);
  assert.match(index, /Game download hiccup — trying again/);
  assert.match(index, /Game failed to start after 3 tries/);
});

test("chunk stall aborts + cancels; progress monotonic and total-less", () => {
  assert.match(ridge, /c\.abort\(\);try\{await reader\.cancel\(\)\}catch\{\}throw Error\(`download stalled`\)/);
  assert.match(ridge, /this\._loadParts\[e\]=Math\.max\(this\._loadParts\[e\]\|\|0,frac\)/);
  assert.match(ridge, /got\/\(got\+4e6\)/); // no content-length: MB progress
  // Round 16: decoder bundled in ridge.js; no decoder fetch/stall race.
  assert.match(ridge, /r\.setMeshoptDecoder\(MeshoptDecoder\)/);
  assert.doesNotMatch(ridge, /this\._meshopt/);
});

test("focus-visible ring everywhere; overlay clicks keep focus", () => {
  assert.match(styles, /button:focus-visible/);
  assert.match(styles, /canvas:focus-visible/);
  assert.match(styles, /prefers-reduced-motion: reduce/);
  assert.match(index, /if \(canvas && !canvas\.inert && !main\?\.inert\)/);
});

test("lows: kit SR note, log, HUD clamps, tamper guards, progressbar", () => {
  assert.match(ridge, /of 4\.`\),this\.note\(this\.status\),this\.enterCampVisual/);
  assert.match(index, /Field kit on \$\{hud\.campKitCount\} of 4\. Press to swap back/); // round 15 direction label
  assert.match(index, /Battle log, newest first" tabIndex=\{0\}/);
  assert.match(index, /const clampHp = /);
  assert.match(index, /aria-atomic="true"/);
  assert.match(ridge, /Array\.isArray\(e\)\)return null/);
  assert.match(ridge, /!Array\.isArray\(savedAudio\)/);
  assert.match(ridge, /aria-valuetext`,e\+`% loaded`/);
  assert.match(patches, /Tenth playtest fix/);
});
