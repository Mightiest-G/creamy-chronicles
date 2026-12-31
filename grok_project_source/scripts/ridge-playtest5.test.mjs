import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import vm from "node:vm";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const sw = read("../public/sw.js");
const loadRidge = read("../src/load-ridge.ts");
const eslint = read("../eslint.config.mjs");

test("SW cache is versioned by the ridge content hash; matches are exact", async () => {
  const hash = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v\\d+b?-${hash}"`));
  assert.match(loadRidge, new RegExp(`ridge\\.js\\?v=\\d+-${hash}`));
  assert.match(sw, new RegExp(`/game/ridge\\.js\\?v=\\d+-${hash}`));
  assert.doesNotMatch(sw, /ignoreSearch/);

  // A ?v= bump must miss the old cached ridge and fetch the new one.
  const handlers = {};
  const stores = new Map();
  const cacheFor = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const map = stores.get(name);
    return {
      add: async () => {},
      put: async (req, res) => map.set(typeof req === "string" ? req : req.url, res),
      match: async (req) => map.get(typeof req === "string" ? req : req.url),
    };
  };
  const version = sw.match(/const VERSION = "([^"]+)"/)[1];
  const shell = cacheFor(`${version}-shell`);
  await shell.put("https://creamy.example/game/ridge.js?v=OLD", new Response("old ridge"));
  const self = {
    location: { origin: "https://creamy.example" },
    addEventListener: (type, fn) => (handlers[type] = fn),
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
  };
  const caches = {
    open: async (name) => cacheFor(name),
    keys: async () => [...stores.keys()],
    delete: async (name) => stores.delete(name),
  };
  const fetchStub = async () => new Response("new ridge");
  vm.runInNewContext(sw, { self, caches, fetch: fetchStub, URL, Response, Request, console });
  let responded;
  handlers.fetch({
    request: {
      method: "GET",
      mode: "cors",
      url: `https://creamy.example/game/ridge.js?v=20261229-${hash}`,
      headers: new Headers(),
    },
    respondWith: (p) => (responded = p),
  });
  assert.equal(await (await responded).text(), "new ridge", "bumped ?v= serves new ridge");

  // Activation prunes older generations (incl. fixed-name v4), keeps models.
  stores.set("creamy-v4-shell", new Map());
  stores.set("creamy-v3-runtime", new Map());
  stores.set("creamy-v4-runtime", new Map());
  stores.set("creamy-models-v2", new Map());
  let activated;
  handlers.activate({ waitUntil: (p) => (activated = p) });
  await activated;
  // Round 10: old shells and superseded runtimes are pruned, but the
  // newest old runtime is kept one generation for audio migration.
  assert.ok(!stores.has("creamy-v4-shell") && !stores.has("creamy-v3-runtime"), "old generations pruned");
  assert.ok(stores.has("creamy-v4-runtime"), "newest old runtime kept for migration");
  assert.ok(stores.has("creamy-models-v2"), "model cache survives");
  assert.ok(stores.has(`${version}-shell`), "current shell kept");
  assert.match(index, /updateViaCache: "none"/);
});

test("hidden tab pauses the chain; return resumes and announces", () => {
  assert.match(ridge, /this\.togglePause\(\);this\._autoPaused=this\.paused/); // round 14 no false auto-pause
  assert.match(ridge, /paused while the tab was hidden and has now resumed/);
  assert.match(ridge, /still paused\. Press Esc or Resume/);
  // Movement clock excludes paused/hidden time instead of jumping to done.
  assert.match(ridge, /if\(!this\.paused&&document\.visibilityState!==`hidden`\)elapsed\+=dt/);
  assert.doesNotMatch(ridge, /onVis=\(\)=>\{document\.visibilityState===`visible`&&this\.ctx\?\.resume\(\)\}/);
});

test("live region outside inert main + loading status fallback; overlays trap focus", () => {
  assert.equal(index.match(/aria-live/g).length, 1, "single HUD live region, outside main round 17");
  assert.match(ridge, /aria-live.*polite/); // loading label fallback
  assert.match(index, /inert=\{overlayOpen\}/);
  assert.match(index, /aria-modal="true"/);
  assert.match(index, /document\.addEventListener\("keydown", trap, true\)/);
  assert.match(ridge, /_bgInert\(on\)\{let m=document\.querySelector\(`main`\);if\(m\)m\.inert=on/);
  assert.match(ridge, /t\.setAttribute\(`aria-modal`,`true`\),t\.setAttribute\(`aria-label`,`Creamy Chronicles title screen/);
  assert.match(ridge, /wrap\.dataset\.creamyAudio=`1`/);
});

test("lint ignores the minified bundle, not the hand-written SW", () => {
  assert.match(eslint, /"public\/game\/\*\*"/);
  assert.doesNotMatch(eslint, /"public\/sw\.js"/);
});
