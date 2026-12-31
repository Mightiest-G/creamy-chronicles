// Round 17 (Gabriel loop, 2026-12-30): pressed styling, deploy cancel
// tap/Esc wired, SR live region outside inert main, revive visuals on
// reset/camp, decoder fail-fast fallback. Maya versioned URLs kept.
// creamy-v17.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const sw = read("../public/sw.js");
const load = read("../src/load-ridge.ts");
test("SW/load hash matches ridge.js, creamy-v17b", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v17b-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261230-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261230-${h}`));
});
test("pressed styling sighted + SR", () => {
  assert.match(index, /pressedLook/);
  assert.match(index, /aria-pressed=\{hud\.pendingAmbush\}/);
  assert.match(ridge, /b\.style\.boxShadow=on\?`inset 0 0 0 2px #c9a86a`/);
  assert.match(ridge, /this\._syncAudioBtns\?\.\(\)/);
});
test("deploy cancel tap and Esc wired", () => {
  assert.match(ridge, /cancelDeploy\(\);return\} \/\/ round 17: Esc\/tap cancels deploy/);
  assert.match(ridge, /Cancel deploy \(Esc\)/);
  assert.match(ridge, /loadCancelEl\.style\.display=this\._deploying/);
  assert.match(index, /Cancel deploy and stay in camp/);
  assert.doesNotMatch(ridge, /Esc is ignored until deploy finishes/);
});
test("SR fallback outside inert main + loading status", () => {
  const live = index.indexOf('aria-live="polite"');
  const main = index.indexOf("<main className");
  assert.ok(live > -1 && live < main, "live region before/outside main");
  assert.match(ridge, /r\.setAttribute\(`role`,`status`\),r\.setAttribute\(`aria-live`,`polite`\)/);
});
test("revive visuals + decoder fallback", () => {
  assert.match(ridge, /round 17 revive: fallen bodies\/bars restore/);
  assert.match(ridge, /t\.bar\.scale\.x=1/);
  assert.match(ridge, /_decoderFailed/);
  assert.match(ridge, /Model decoder unavailable in this browser — stand-ins stay up/);
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
});
test("round 17b: SR tap bypass, main-inert focus, deploying rescue", () => {
  assert.match(index, /e\.detail > 0 && suppressAt\.current/);
  assert.match(index, /!canvas\.inert && !main\?\.inert/);
  assert.doesNotMatch(index, /overlayOpen \|\| hud\.deploying\) return/);
  assert.match(sw, /creamy-v17b-/);
});
