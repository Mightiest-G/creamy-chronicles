// Ninth playtest fixes (Gabriel loop, 2026-12-29): kit 0/3 label +
// second-press cancel truthful, audio row usable while paused,
// cache.match/open/put/read timeouts, paused loop idles off rAF.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const dts = read("../src/game-ridge.d.ts");
const sw = read("../public/sw.js");
const load = read("../src/load-ridge.ts");

test("SW/load hash matches ridge.js, creamy-v21, model URLs kept", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v21-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.equal(ridge.match(/\.glb\?v=20261229/g).length, 4);
});

test("kit count is actual, label shows n/4 and cancel while pending", () => {
  assert.match(ridge, /campKitCount:\[`valerie`,`maya`,`bianca`,`luna`\]\.filter/);
  assert.match(ridge, /this\.campKitShown=inKit===4\?`intact`:inKit===0\?`underwear`:`partial`/);
  assert.match(ridge, /Field kit 0 of 4/);
  assert.match(ridge, /Press again to cancel/);
  assert.match(ridge, /Camp clothes on — field kit 0 of 4/);
  assert.match(index, />\s*Field kit\s*</); // round 16 stable visible label, n/4 in aria-label
  assert.match(index, /campKitCount === 4 \? true : hud\.campKitCount > 0 \? "mixed" : false/);
  assert.match(dts, /campKitCount: number;/);
});

test("audio row inert while paused; trap dialog-only; no blur to inert canvas", () => {
  // round 14: audio buttons leaked into Tab behind the modal
  assert.match(index, /if \(audio && overlayOpen\) audio\.inert = true;/);
  assert.doesNotMatch(index, /\[data-creamy-audio\] button:not\(:disabled\)/);
  assert.match(ridge, /ev\.detail>0&&!this\.paused&&this\.ended===`none`/);
});

test("cache open/match/put and body reads time out instead of hanging", () => {
  assert.match(ridge, /race\(caches\.open\(`creamy-models-v2`\),3e3\)/);
  assert.match(ridge, /race\(cache\.match\(e\),3e3\)/);
  assert.match(ridge, /race\(cache\.put\(e,new Response\(buf/);
  assert.match(ridge, /race\(reader\.read\(\),2e4\)/);
  assert.match(ridge, /cache timeout/);
});

test("paused loop idles on a 500ms poll, wakes on emit/resume", () => {
  assert.match(ridge, /this\._pausedTimer=window\.setTimeout\(\(\)=>\{this\._pausedTimer=0;this\.loop\(performance\.now\(\)\)\},500\)/);
  assert.match(ridge, /if\(!this\.paused&&this\._pausedTimer\)\{window\.clearTimeout\(this\._pausedTimer\)/);
  assert.match(ridge, /dispose\(\)\{if\(this\.dead\)return;this\.dead=!0,cancelAnimationFrame\(this\.raf\);window\.clearTimeout\(this\._pausedTimer\)/);
  // Settled paused frame still repaints on emit/orbit via rAF path.
  assert.match(ridge, /emit\(\)\{this\._pausedFrame=!1;/);
});
