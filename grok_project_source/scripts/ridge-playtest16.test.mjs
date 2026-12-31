// Round 16 (Gabriel better routes, 2026-12-30): decoder bundled in
// ridge.js, combat kits preload/stream before deploy, unified pointer
// tap gate for tiles + buttons, stable visible labels with state in
// aria only. Maya versioned URLs kept. creamy-v17.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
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

test("decoder vendored inside ridge.js; no separate fetch or stall path", () => {
  assert.match(ridge, /var MeshoptDecoder = \(function \(\) \{/);
  assert.match(ridge, /Built from meshoptimizer 1\.1/);
  assert.match(ridge, /r\.setMeshoptDecoder\(MeshoptDecoder\)/);
  assert.doesNotMatch(ridge, /meshopt_decoder|this\._meshopt|model decoder failed/);
  assert.doesNotMatch(sw, /meshopt_decoder/);
  assert.equal(existsSync(new URL("../public/game/meshopt_decoder.module.js", import.meta.url)), false);
  // Model fetch is not gated on decoder readiness (parse awaits ready).
  assert.doesNotMatch(ridge, /await[^;]*MeshoptDecoder\.ready/);
});

test("combat kits preload with camp models and stream intact-first", () => {
  assert.match(ridge, /this\._loadT0=performance\.now\(\),this\.loadHero\(\),this\.loadFieldKits\(\),this\.showTitle\(\)/);
  assert.doesNotMatch(ridge, /this\.loadFieldKits\(\),this\.emit\(\)\}\)\}/);
  assert.match(ridge, /this\.heroDone=!0,this\.emit\(\)\}\)\}/);
  assert.match(ridge, /let intact=missing\.filter\(\(\[,kind\]\)=>kind===`intact`\),damaged=missing\.filter/);
  assert.match(ridge, /Promise\.allSettled\(intact\.map\(one\)\)\.then\(\(\)=>Promise\.allSettled\(damaged\.map\(one\)\)\)/);
  assert.match(ridge, /kind===`intact`\?`high`:`low`/);
  assert.match(ridge, /this\._kitAt\[who\+`-`\+kind\]=Math\.round\(performance\.now\(\)/);
});

test("deploy gates on intact 3/3 only, truthful n/3, camp fallback named", () => {
  assert.match(ridge, /if\(intactN\(\)===3\)\{this\.beginBattle\(\);return\}/);
  assert.match(ridge, /let label=\(\)=>`Loading combat kits… \$\{intactN\(\)\}\/3`/);
  assert.match(ridge, /if\(kind===`intact`&&this\._deploying\)\{this\.loadLabel=`Loading combat kits… \$\{n\}\/3`/);
  assert.match(ridge, /Deploying with field kit \$\{n\} of 3 — camp clothes stay on the rest until their kits arrive\./);
  assert.doesNotMatch(ridge, /Deploy stalled/);
  assert.match(ridge, /cancelDeploy\(\);return\} \/\/ round 17: Esc\/tap cancels deploy/); // round 17 supersedes Esc-ignored
});

test("pointer events unified: tiles and buttons share the 800ms tap rule", () => {
  // Canvas tiles
  assert.match(ridge, /window\.addEventListener\(`pointerdown`,this\.onDown\)/);
  assert.match(ridge, /try\{e\.target\.setPointerCapture\(e\.pointerId\)\}catch\{\}/);
  assert.match(ridge, /held>800/);
  assert.match(ridge, /addEventListener\(`contextmenu`,e=>\{e\.preventDefault\(\);this\.down=null\}\)/);
  // Ridge DOM buttons (audio + title) via _gateTap
  assert.match(ridge, /_gateTap\(b\)\{/);
  assert.match(ridge, /if\(held>800\|\|outside\|\|e\.button!==0&&e\.pointerType!==`touch`\)suppress\(\)/);
  assert.match(ridge, /b\.addEventListener\(`pointercancel`/);
  assert.match(ridge, /b\.addEventListener\(`contextmenu`,e=>\{e\.preventDefault\(\),down=null,suppress\(\)\}\)/);
  assert.match(ridge, /let gate=this\._gateTap\(b\)/);
  assert.match(ridge, /let gateI=this\._gateTap\(i\)/);
  assert.match(ridge, /let gateA=this\._gateTap\(a\)/);
  // React buttons via useTapGate; activation once, on click
  assert.match(index, /function useTapGate\(/);
  assert.match(index, /onPointerDown:/);
  assert.match(index, /onPointerUp:/);
  assert.match(index, /onPointerCancel:/);
  assert.match(index, /onContextMenu:/);
  assert.match(index, /e\.currentTarget\.setPointerCapture\(e\.pointerId\)/);
  assert.match(index, /if \(held > 800 \|\| outside/);
  assert.match(index, /const tap = useTapGate\(/);
  assert.match(index, /const pauseTap = useTapGate\(/);
  assert.doesNotMatch(index, /onTouchStart|onMouseDown/);
  assert.doesNotMatch(ridge, /touchstart|mousedown/);
});

test("stable visible labels; state in aria-pressed/aria-label only", () => {
  assert.match(index, /aria-label="Pause"\s+aria-pressed=\{hud\.paused\}/);
  assert.doesNotMatch(index, /hud\.paused \? <Play/);
  assert.match(index, />\s*Field kit\s*</);
  assert.doesNotMatch(index, /Field kit \(\$\{hud\.campKitCount\}\/3\)/);
  assert.match(index, /Field kit on \$\{hud\.campKitCount\} of 3\. Press to swap back to camp clothes\./);
  assert.match(index, /aria-label="Cover ambush"[\s\S]*?aria-pressed=\{hud\.pendingAmbush\}/);
  assert.match(index, /aria-label="Reset the ridge"\s+aria-pressed=\{hud\.resetQueued\}/);
  assert.doesNotMatch(index, /Cancel ambush|Reset queued" : "Reset|Camp queued" : "Camp/);
  // Music / Sound effects: fixed text, pressed carries on/off
  assert.match(ridge, /this\.musicBtn=mk\(`Music`/);
  assert.match(ridge, /this\.sfxBtn=mk\(`Sound effects`/);
  assert.doesNotMatch(ridge, /set\(!get\(\)\),b\.textContent=label/);
  assert.match(patches, /Round 16|Sixteenth/);
});

test("Maya versioned URLs kept", () => {
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
  assert.match(ridge, /!e\.includes\(`maya`\)/);
});
