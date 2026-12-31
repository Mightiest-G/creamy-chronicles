// Round 18 (Gabriel loop, 2026-12-30): SW per-class timeouts +
// transient precache retry + retry-variant cache exclusion + runtime
// prune on put + two-level chunk scan, HUD max/pct sanitizing,
// loadRidge module validation. Maya versioned URLs kept. creamy-v21.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const sw = read("../public/sw.js");
const load = read("../src/load-ridge.ts");
test("SW/load hash matches ridge.js, creamy-v21", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v21-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
});
test("SW timeouts per class, runtime bounded, nav retry (round 19 stall/bounded)", () => {
  assert.match(sw, /NAV_TIMEOUT_MS = 4000/);
  // Round 19 superseded the total-download runtime deadline with a
  // stall deadline and bounded the nav retry.
  assert.match(sw, /RUNTIME_STALL_MS = 12000/);
  assert.match(sw, /fetchStallGuard\(request\)/);
  assert.match(sw, /fetchStallGuard\(request\.url\)/);
  assert.match(sw, /NAV_RETRY_TIMEOUT_MS = 12000/);
});
test("SW precache retries transient once, 4xx fails fast, two-level scan", () => {
  assert.match(sw, /async function fetchRetry/);
  assert.match(sw, /out\.ok \|\| out\.status < 500 \|\| attempt === 2/);
  assert.match(sw, /for \(let level = 0; level < 8 && frontier\.length; level\+\+\)/); // round 19: to frontier-empty, cap 8
  assert.match(sw, /js\|css\|wasm/);
});
test("SW cache: retry variants not stored, runtime pruned on put", () => {
  assert.ok(sw.includes("retry=/.test(request.url)"));
  assert.match(sw, /cacheName === RUNTIME \? pruneRuntime\(\)/);
  // models still page-owned, never SW-cached
  assert.match(sw, /url\.pathname\.endsWith\("\.glb"\)\) return;/);
});
test("HUD max/pct sanitized, progressbar valid", () => {
  assert.match(index, /const safeMax =/);
  assert.match(index, /aria-valuemax=\{maxShown\}/);
  assert.match(index, /pctShown !== null/);
  assert.doesNotMatch(index, /\{hpShown\}\/\{hud\.maxHp\}/);
});
test("loadRidge validates module shape so bad chunk retries", () => {
  assert.match(load, /typeof mod\.RidgeGame !== "function"/);
  assert.match(load, /ridge chunk missing RidgeGame/);
});
