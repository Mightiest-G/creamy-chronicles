// Eighth playtest fixes (Gabriel loop, 2026-12-29): kit partial-arrival
// direction/label, retry-success model caching + no-Cache-API fallback,
// paused repaint, HUD padding under the fixed audio row.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const dts = read("../src/game-ridge.d.ts");
const sw = read("../public/sw.js");

test("Maya head-fix URLs stay versioned (round 10: all models)", () => {
  assert.equal(ridge.match(/\.glb\?v=20261229/g).length, 4);
  assert.match(sw, /const VERSION = "creamy-v\d+-[0-9a-f]{8}"/); // v9 round 9
});

test("kit partial state carries its direction; label follows it", () => {
  assert.match(ridge, /campKitTarget=`underwear`/);
  assert.match(ridge, /this\.campWear=next;this\.campKitTarget=next;/);
  assert.match(ridge, /campKitTarget:this\.campKitTarget\?\?this\.campWear/);
  // Arrival completion recomputes toward the target in enterCampVisual,
  // so a late camp body finishes a partial camp-clothes swap too.
  assert.match(ridge, /let tgt=this\.campKitTarget\|\|this\.campWear/);
  assert.match(index, /Field kit \(\$\{hud\.campKitCount\}\/3\)/); // round 14 stable label, n/3 kept
  assert.match(index, /campKitCount > 0 \? "mixed"/);
  assert.match(dts, /campKitTarget: string;/);
});

test("retry success is cached; corrupt cache evicted; no Cache API is fine", () => {
  // Cache write happens after a successful parse, on any attempt — not
  // only attempt 1, and not before the body is known good.
  assert.match(ridge, /if\(cache&&!fromCache\)\{try\{await race\(cache\.put\(e,new Response\(buf/); // round 9 timeout race
  assert.ok(!ridge.includes("if(cache&&i===1)"), "attempt-1-only caching gone");
  assert.match(ridge, /if\(\(fromCache\|\|migrated\)&&cache\)\{cache\.delete\(e\)\.catch/); // round 10 migration eviction
  assert.match(ridge, /typeof caches!==`undefined`/);
  assert.match(ridge, /catch\{cache=null\}/);
});

test("paused scene repaints on state change and orbit, not only once", () => {
  assert.match(ridge, /emit\(\)\{this\._pausedFrame=!1;/);
  assert.match(ridge, /if\(this\.paused\)\{let moved=!1;try\{moved=!!this\.controls\?\.\update\(\)\}catch\{\}if\(!this\._pausedFrame\|\|moved\)/);
  assert.match(ridge, /resize\(\)\{this\._pausedFrame=!1;/);
});

test("HUD bottom padding reserves the fixed audio row", () => {
  assert.match(index, /paddingBottom: "calc\(max\(0\.75rem, env\(safe-area-inset-bottom\)\) \+ 3\.5rem\)"/);
  assert.match(index, /max-h-\[calc\(100dvh-5\.5rem\)\]/);
  assert.match(ridge, /right:max\(12px,env\(safe-area-inset-right\)\);bottom:max\(12px,env\(safe-area-inset-bottom\)\)/);
});
