// Eleventh playtest fixes (Gabriel loop, 2026-12-29): Pause width
// (button keeps 44px, dialog bounded) and AbortError handling (SW
// answers 503 instead of rejecting respondWith, precache timeouts
// named, ridge fetch abort normalized, dead game stays silent).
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
const patches = read("./ridge-patches.md");

test("SW/load hash matches ridge.js, creamy-v24", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v24-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261231-${h}`));
});

test("Pause width: button shrink-0 44px, title min-w-0, dialog bounded", () => {
  assert.match(index, /aria-label="Pause"/); // round 14 stable toggle label
  assert.match(index, /inline-flex size-11 shrink-0 items-center justify-center rounded-lg border text-fg/); // round 17 pressed styling
  assert.match(index, /<div className="min-w-0">\s*<p className="font-display text-xl leading-none text-accent">Creamy Chronicles<\/p>/);
  assert.match(index, /aria-label="Paused" className="max-h-\[calc\(100dvh-2rem\)\] w-\[min\(24rem,calc\(100vw-2rem\)\)\] overflow-auto/);
});

test("AbortError: ridge fetch abort normalized, dead game silent", () => {
  assert.match(ridge, /err&&err\.name===`AbortError`\?`download stalled`/);
  assert.match(ridge, /\.catch\(e=>\{if\(this\.dead\)return;console\.error\(e\),this\.error=!0/);
  assert.match(ridge, /failKits\+=1;if\(this\.dead\)return;console\.error\(err\)/);
  // Audio play() interruptions stay caught (AbortError from pause()).
  assert.equal((ridge.match(/\.play\(\)\.catch\(/g) || []).length >= 6, true);
});

function loadSw(fetchStub) {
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
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
  };
  const caches = {
    open: async (name) => cacheFor(name),
    keys: async () => [...stores.keys()],
    delete: async (name) => stores.delete(name),
  };
  vm.runInNewContext(sw, { self, caches, fetch: fetchStub, URL, Response, Request, Headers, console, AbortSignal, setTimeout });
  return handlers;
}
const abortErr = () => Object.assign(new Error("The operation was aborted"), { name: "AbortError" });

test("AbortError: SW navigation/cache/range answer 503, never reject", async () => {
  const handlers = loadSw(async () => { throw abortErr(); });
  let responded;
  const fire = (request) => { handlers.fetch({ request, respondWith: (p) => (responded = p) }); return responded; };
  const nav = await fire({ method: "GET", mode: "navigate", url: "https://creamy.example/", headers: new Headers() });
  assert.equal(nav.status, 503);
  assert.match(await nav.text(), /offline and the game has not downloaded yet/);
  const asset = await fire({ method: "GET", mode: "cors", url: "https://creamy.example/assets/index-AAA.js", headers: new Headers() });
  assert.equal(asset.status, 503);
  const audio = await fire({ method: "GET", mode: "cors", url: "https://pub-x.r2.dev/audio/bgm/t.mp3?v=20261229", headers: new Headers({ range: "bytes=0-9" }) });
  assert.equal(audio.status, 503);
});

test("AbortError: precache timeout named, still fail-closed", async () => {
  const handlers = loadSw(async (input) => {
    const url = typeof input === "string" ? input : input.url;
    if (url.includes("ridge.js")) throw Object.assign(new Error("timed out"), { name: "TimeoutError" });
    return new Response('<script src="/assets/index-AAA.js"></script>', { status: 200 });
  });
  let installed;
  handlers.install({ waitUntil: (p) => (installed = p) });
  await assert.rejects(installed, /precache .*ridge\.js.*: timed out/);
});

test("patches doc records eleventh fix", () => {
  assert.match(patches, /Eleventh playtest fix/);
});
