import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const sw = read("../public/sw.js");
const loadRidge = read("../src/load-ridge.ts");

test("offline: install precaches the hashed bundle, CSS and route chunk", async () => {
  const handlers = {};
  const stores = new Map();
  const html =
    '<script src="/assets/index-AAA.js"></script><link href="/assets/styles-BBB.css">';
  const bodies = {
    "/": html,
    "/assets/index-AAA.js": 'import("./assets/routes-CCC.js")',
    "/assets/styles-BBB.css": "body{}",
    "/assets/routes-CCC.js": "export {}",
  };
  const fetchStub = async (input) => {
    const url = typeof input === "string" ? input : input.url;
    const path = url.startsWith("http") ? new URL(url).pathname : url.split("?")[0];
    return new Response(bodies[path] ?? "ok", { status: 200 });
  };
  const cacheFor = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const map = stores.get(name);
    return {
      add: async (req) => { const url = typeof req === "string" ? req : new URL(req.url).pathname + new URL(req.url).search; map.set(url, await fetchStub(url)); },
      put: async (req, res) => map.set(typeof req === "string" ? req : req.url, res),
      match: async (req) => map.get(typeof req === "string" ? req : req.url),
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
  // The SW precaches with `new Request(url, { cache: "reload" })`; in a
  // browser relative URLs resolve against the SW scope, in Node they need
  // an explicit base.
  class SwRequest extends Request {
    constructor(input, init) {
      super(new URL(input, "https://creamy.example"), init);
    }
  }
  vm.runInNewContext(sw, { self, caches, fetch: fetchStub, URL, Response, Request: SwRequest, console });

  let installed;
  handlers.install({ waitUntil: (p) => (installed = p) });
  await installed;
  const version = sw.match(/const VERSION = "([^"]+)"/)[1];
  const shell = stores.get(`${version}-shell`);
  assert.ok(shell, "current shell cache exists");
  for (const url of [
    "/",
    "/assets/index-AAA.js",
    "/assets/styles-BBB.css",
    "/assets/routes-CCC.js",
    "/game/meshopt_decoder.module.js",
  ]) {
    assert.ok(shell.has(url), `precached ${url}`);
  }
  const v = loadRidge.match(/ridge\.js\?v=([\w-]+)/)[1];
  assert.ok(shell.has(`/game/ridge.js?v=${v}`), "precached current ridge");

  // Activation drops old shell generations but keeps the model cache.
  stores.set("creamy-v3-shell", new Map());
  stores.set("creamy-models-v2", new Map());
  let activated;
  handlers.activate({ waitUntil: (p) => (activated = p) });
  await activated;
  assert.ok(!stores.has("creamy-v3-shell"), "old shell deleted");
  assert.ok(stores.has("creamy-models-v2"), "model cache survives");
  assert.ok(stores.has(`${version}-shell`), "current shell kept");

  // Offline audio range requests are answered from the cached full file.
  const runtime = cacheFor(`${version}-runtime`);
  await runtime.put(
    "https://x.r2.dev/audio/bgm/theme.mp3",
    new Response("0123456789", { headers: { "Content-Type": "audio/mpeg" } }),
  );
  let responded;
  handlers.fetch({
    request: {
      method: "GET",
      mode: "cors",
      url: "https://x.r2.dev/audio/bgm/theme.mp3",
      headers: new Headers({ range: "bytes=2-5" }),
    },
    respondWith: (p) => (responded = p),
  });
  const res = await responded;
  assert.equal(res.status, 206);
  assert.equal(res.headers.get("content-range"), "bytes 2-5/10");
  assert.equal(await res.text(), "2345");
});

test("Enter confirms the tile: pointer focus returns to the canvas", () => {
  assert.match(index, /if \(e\.detail > 0\) \{\s+const canvas = document\.querySelector\("canvas"\);\s+if \(canvas && !canvas\.inert\) \{\s+e\.currentTarget\.blur\(\);\s+canvas\.focus/); // round 10: never blur into the inert canvas
  // Arrow keys / hotkeys release a focused HUD button before Enter.
  assert.match(ridge, /let releaseFocus=\(\)=>\{if\(tag===`BUTTON`\)\{e\.target\.blur\?\.\(\);this\.renderer\.domElement\.focus/);
  assert.match(ridge, /if\(d\)\{e\.preventDefault\(\),releaseFocus\(\);/);
  assert.match(ridge, /if\(ev\.detail>0&&!this\.paused&&this\.ended===`none`\)\{b\.blur\(\);this\.renderer\.domElement\.focus/); // round 9: not while paused
});

test("announcements are immediate, batched only within the moment", () => {
  assert.match(ridge, /let joined=this\._announceBatch\.join\(` `\)/); // round 15
  assert.doesNotMatch(ridge, /_announceQ\.shift/);
  assert.doesNotMatch(ridge, /\},1600\)\}emit/);
});

test("Start over a save asks first; tampered saves display what loads", () => {
  assert.match(ridge, /let armed=!1,armTimer=0,disarm=\(\)=>/); // seventh: arm disarms
  assert.match(ridge, /will be erased — press again to confirm/);
  // One validator feeds title display, _hasSave and load().
  assert.match(ridge, /_readSave\(\)\{/);
  assert.match(ridge, /loyalty>9999\)return null/);
  assert.match(ridge, /return\{loyalty:Math\.floor\(loyalty\)/);
  assert.match(ridge, /load\(\)\{let e=this\._readSave\(\);e&&\(this\.loyalty=e\.loyalty,this\.talks=e\.talks\)\}/);
  assert.match(ridge, /showTitle\(\)\{if\(this\.titleEl\)return;let e=this\._readSave\(\);/);
});

test("kit button reports pressed state; talk loyalty clamps at 5", () => {
  assert.match(index, /aria-pressed=\{hud\.campKitCount === 3 \? true : hud\.campKitCount > 0 \? "mixed" : false\}/); // round 9: count-based
  assert.match(ridge, /gain=this\.loyalty>=5\?0:/);
  assert.match(ridge, /n<5&&\(this\.loyalty=Math\.min\(5,n\+gain\)\)/);
});

test("C during the enemy turn queues camp and announces it", () => {
  assert.match(ridge, /this\.campQueued=!this\.campQueued/);
  assert.match(ridge, /Return to camp queued — it runs when this action finishes\. Press C again to cancel\./);
  assert.match(ridge, /if\(this\.campQueued&&!this\.busy&&this\.mode===`tactics`&&!this\._camping\)/);
  assert.match(ridge, /canCamp:this\.mode===`tactics`,campQueued:!!this\.campQueued/);
  assert.match(index, /aria-pressed=\{hud\.campQueued\}/); // round 14 stable label
  assert.match(index, /aria-pressed=\{hud\.campQueued\}/);
});
