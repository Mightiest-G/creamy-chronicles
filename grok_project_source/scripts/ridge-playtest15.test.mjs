// Fifteenth playtest fixes (Gabriel loop, 2026-12-30): right-click tap,
// tap timeout, modifier chords, kit label direction, mode help, save
// version, SW nav timeout + quoted chunk scan, pause SFX, announce
// re-announce. Maya versioned URLs kept. creamy-v17.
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

test("SW/load hash matches ridge.js, creamy-v20", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v20-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261230-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261230-${h}`));
});

test("right/middle click never taps; held press times out; menu clears tap", () => {
  assert.match(ridge, /if\(e\.button!==0&&e\.pointerType!==`touch`\)return;if\(this\.down\)/);
  assert.match(ridge, /held>800/);
  assert.match(ridge, /addEventListener\(`contextmenu`,e=>\{e\.preventDefault\(\);this\.down=null\}\)/);
  assert.match(ridge, /addEventListener\(`pointercancel`,this\.onCancel\)/);
});

test("modifier chords do not fire game keys; Esc deploy guard kept", () => {
  assert.match(ridge, /if\(e\.ctrlKey\|\|e\.metaKey\|\|e\.altKey\)return;/);
  assert.match(ridge, /cancelDeploy\(\);return\} \/\/ round 17: Esc\/tap cancels deploy/); // round 17 supersedes Esc-ignored
});

test("kit label names direction and next action", () => {
  assert.match(index, /campKitTarget === "intact" \? `Field kit on \$\{hud\.campKitCount\} of 3\. Press to swap back to camp clothes\.`/);
  assert.match(index, /camp clothes on \$\{3 - hud\.campKitCount\} of 3\. Press to put the field kit on\./);
});

test("help is mode-specific and touch line covers reset/pause", () => {
  assert.match(index, /Keys in camp: T talk · K kit · G deploy · Esc pause/);
  assert.match(index, /Keys in battle: arrows\/WASD tile/);
  assert.match(index, /ambush, hold, reset, camp, or pause/);
});

test("save version rejected when wrong; audio prefs strict boolean; loyalty clamp kept", () => {
  assert.match(ridge, /if\(e\.v!==undefined&&e\.v!==1\)return null;/);
  assert.match(ridge, /typeof savedAudio\.music===`boolean`/);
  assert.match(ridge, /loyalty>9999\)return null/);
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
});

test("SW nav timeout, quoted chunk scan, fail-closed kept", () => {
  assert.match(sw, /fetch\(request, \{ signal: timeoutSignal\(NAV_TIMEOUT_MS\) \}\)/); // round 18 per-class
  assert.match(sw, /import\\\(\\s\*\[\"'`\]/);
  assert.match(sw, /precache: no hashed assets in document/);
  assert.doesNotMatch(sw, /matchAll\(\/assets\\\//);
});

test("pause suspends active SFX; identical announce re-announces", () => {
  assert.match(ridge, /for\(let a of this\._au\.active\?\?\[\]\)a\.pause\(\)\}this\.note\(`Paused\./);
  assert.match(ridge, /_announceFlip/);
  assert.match(patches, /Fifteenth playtest fix/);
});
