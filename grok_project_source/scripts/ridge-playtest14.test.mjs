// Fourteenth playtest fixes (Gabriel loop, 2026-12-30): Esc ignored
// while deploying, hidden-deploy false pause, audio inert behind
// modal, stable toggle labels, music never restarts paused/hidden,
// touch cancel, loading focus trap, decoder retry + parse bound,
// loyalty unlock note. Maya versioned URLs kept. creamy-v17.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const sw = read("../public/sw.js");
const load = read("../src/load-ridge.ts");
const patches = read("./ridge-patches.md");

test("SW/load hash matches ridge.js, creamy-v17b", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v17b-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261230-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261230-${h}`));
});

test("Esc cancels deploy round 17; Pause disabled; no false hidden pause", () => {
  assert.match(ridge, /cancelDeploy\(\);return\} \/\/ round 17: Esc\/tap cancels deploy/); // round 17 supersedes Esc-ignored
  assert.match(ridge, /if\(this\._deploying\)\{e\.preventDefault\(\),this\.cancelDeploy/);
  assert.match(ridge, /togglePause\(\)\{if\(this\.dead\|\|this\.mode===`brief`\|\|this\.ended!==`none`\|\|this\._deploying/);
  assert.match(index, /disabled=\{hud\.deploying\}/);
  assert.match(ridge, /deploying:!!this\._deploying/);
  assert.match(ridge, /!this\._deploying&&!this\.titleEl/);
  assert.match(ridge, /this\.togglePause\(\);this\._autoPaused=this\.paused/);
});

test("audio row inert behind modal, trap is dialog-only", () => {
  assert.match(index, /if \(audio && overlayOpen\) audio\.inert = true;/);
  assert.doesNotMatch(index, /data-creamy-audio\] button/);
  assert.match(ridge, /this\.paused\|\|this\.ended!==`none`\|\|\(this\.loadEl/);
});

test("stable toggle labels, aria-pressed carries state", () => {
  assert.match(index, /aria-label="Pause"\s+aria-pressed=\{hud\.paused\}/);
  assert.doesNotMatch(index, /hud\.paused \? "Resume" : "Pause"/);
  assert.match(index, /aria-label="Cover ambush"/);
  assert.doesNotMatch(index, /Cancel ambush|Reset queued" : "Reset|Camp queued" : "Camp/);
  assert.match(ridge, /b\.textContent=label,b\.setAttribute\(`aria-pressed`/);
  assert.doesNotMatch(ridge, /label\+\(get\(\)\?`: On`/);
});

test("music never restarts while paused/hidden; paths kept", () => {
  assert.match(ridge, /if\(this\.musicOn&&!this\.paused&&document\.visibilityState!==`hidden`\)\{a\.bgm\.volume=0;/);
  assert.match(ridge, /if\(this\.musicOn&&!this\.paused&&document\.visibilityState!==`hidden`\)a\.amb\.play/);
  assert.match(ridge, /audio\/bgm\/`\+e\+`\.mp3\?v=20261229/);
  assert.match(ridge, /audio\/sfx\/`\+t\+`\.mp3\?v=20261229/);
});

test("touch cancel: pointerId tap, pointercancel clears, pinch cancels", () => {
  assert.match(ridge, /addEventListener\(`pointercancel`,this\.onCancel\)/);
  assert.match(ridge, /removeEventListener\(`pointercancel`,this\.onCancel\)/);
  assert.match(ridge, /onCancel=e=>\{if\(this\.down&&e\.pointerId===this\.down\.id\)this\.down=null\}/);
  assert.match(ridge, /if\(this\.down\)\{this\.down=null;return\}this\.down=\{x:e\.clientX,y:e\.clientY,id:e\.pointerId,at:performance\.now\(\)\};try\{e\.target\.setPointerCapture\(e\.pointerId\)\}catch\{\}/); // round 15 tap timeout, round 16 capture
  assert.match(ridge, /onUp=e=>\{if\(!this\.down\|\|e\.pointerId!==this\.down\.id\)return;/);
});

test("loading focus: Tab trapped on dialog, no canvas focus inside inert main", () => {
  assert.match(ridge, /e\.code===`Tab`&&this\.loadEl&&this\.loadEl\.style\.display!==`none`/);
  assert.match(index, /if \(hud\.mode === "brief" \|\| overlayOpen\) return;/); // round 17b
  assert.match(index, /!main\?\.inert/);
});

test("bundled decoder + parse bound; kit retry and loyalty unlock kept", () => {
  assert.match(ridge, /var MeshoptDecoder = \(function \(\) \{/); // round 16 vendored in ridge.js
  assert.doesNotMatch(ridge, /this\._meshopt|model decoder failed/);
  assert.match(ridge, /scene=await race\(new Promise\(\(ok,bad\)=>r\.parse/);
  assert.match(ridge, /loadFieldKits\(\)\{if\(this\._kitsLoading\)return;/);
  assert.match(ridge, /before<2&&this\.loyalty>=2\?this\.note\(`Cover partner unlocked/);
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
  assert.match(patches, /Fourteenth playtest fix/);
});
