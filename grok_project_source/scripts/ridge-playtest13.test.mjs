// Thirteenth playtest fixes (Gabriel loop, 2026-12-30): Esc handling
// (deploy cancel, no pause behind title/loading/ended), deploy stall
// abort, pause suspends/resumes audio, Music/Sound aria-pressed sync.
// Maya head versioned URLs kept. creamy-v16.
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

test("SW/load hash matches ridge.js, creamy-v16", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v16-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261230-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261230-${h}`));
});

test("Esc: cancels deploy, never pauses behind title/loading/ended/brief", () => {
  assert.match(ridge, /Still loading combat kits — Esc is ignored/); // round 14: ignore, not cancel
  assert.match(ridge, /if\(this\.mode===`brief`\|\|this\.ended!==`none`\|\|this\.titleEl/);
  assert.match(ridge, /cancelDeploy\(\)\{if\(!this\._deploying\)return;/);
  assert.match(ridge, /Deploy cancelled — still in camp\./);
});

test("deploy flow: ended guard, bounded wait then camp-clothes deploy, hidden tab holds timer", () => {
  assert.match(ridge, /deploy\(\)\{if\(this\.paused\|\|this\.busy\|\|this\._deploying\|\|this\.ended!==`none`\)return;/);
  assert.match(ridge, /cap=this\.heroDone\?12e3:30e3/); // round 16
  assert.match(ridge, /Deploying with field kit \$\{n\} of 3 — camp clothes stay on the rest/); // round 16 truthful fallback
  assert.match(ridge, /if\(this\.paused\|\|document\.hidden\)\{e\+=200;return\}/);
});

test("pause: guarded, suspends music/ambience, resume restarts, announced", () => {
  assert.match(ridge, /togglePause\(\)\{if\(this\.dead\|\|this\.mode===`brief`\|\|this\.ended!==`none`\|\|this\._deploying/);
  assert.match(ridge, /this\.paused=!0,this\.pauseAt=performance\.now\(\);if\(this\._au\)\{this\._au\.bgm\.pause\(\);this\._au\.amb\.pause\(\);for\(let a of this\._au\.active/); // round 15 SFX too
  assert.match(ridge, /Paused\. Press Esc or Resume to continue\./);
  assert.match(ridge, /if\(this\.musicOn&&!this\.paused&&this\._au&&this\._au\.track\)/);
});

test("audio tab toggles: aria-pressed/text synced from state, music-on restarts", () => {
  assert.match(ridge, /this\._syncAudioBtns=\(\)=>/);
  assert.match(ridge, /sync\(this\.musicBtn,`Music`,this\.musicOn\);sync\(this\.sfxBtn,`Sound effects`,this\.sfxOn\)/);
  assert.match(ridge, /if\(v\)\{this\.unlockAudio\(\);if\(!this\.paused&&this\._au\.track\)this\._au\.bgm\.play\(\)/);
  // React inerts the audio row behind pause/ended (round 14), title/loading own inert in ridge
  assert.match(index, /if \(audio && overlayOpen\) audio\.inert = true;/); // round 14: inert behind modal
});

test("Maya head versioned URLs kept", () => {
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
  assert.match(patches, /Thirteenth playtest fix/);
});
