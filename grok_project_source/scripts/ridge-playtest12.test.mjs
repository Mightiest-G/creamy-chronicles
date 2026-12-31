// Twelfth playtest fixes (Gabriel loop, 2026-12-29): kit stalled/failed
// delivery recovery, first-load gating, focus BODY loss, ambush
// wording; Maya head versioned URLs kept. creamy-v17.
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

test("SW/load hash matches ridge.js, creamy-v21", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v21-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261231-${h}`));
});

test("kit delivery recovery: only missing kits, re-entry guard, retry triggers", () => {
  assert.match(ridge, /loadFieldKits\(\)\{if\(this\._kitsLoading\)return;/);
  assert.match(ridge, /missing=all\.filter\(\(\[who,kind\]\)=>!this\.fieldBodies\[who\]\?\.\[kind\]\)/); // round 16
  assert.match(ridge, /let okKits=all\.length-missing\.length/); // round 16
  assert.match(ridge, /Field kits failed \(0 of \$\{all\.length\}\) — camp kits stay on\. Press Field kit to try delivery again\./);
  // swapKit and deploy both re-try a failed delivery
  assert.match(ridge, /retrying=next===`intact`&&missing&&this\.fieldKitsDone&&!this\._kitsLoading;if\(retrying\)this\.loadFieldKits\(\)/);
  assert.match(ridge, /the missing kits did not arrive, so delivery is being tried again/);
  assert.match(ridge, /if\(intactN\(\)<4&&this\.fieldKitsDone&&!this\._kitsLoading\)this\.loadFieldKits\(\)/); // round 16 combat-kit gate
});

test("first-load gating: deploy cap needs heroDone, hub keys blocked while deploying", () => {
  assert.match(ridge, /cap=this\.heroDone\?12e3:30e3/); // round 16: 12s once camp settled, 30s ceiling
  assert.match(ridge, /if\(n<4&&this\._kitsLoading&&waited<=cap\)/);
  assert.match(ridge, /talk\(\)\{if\(this\.paused\|\|this\.mode!==`hub`\|\|this\.busy\|\|this\._deploying\)return;/);
  assert.match(ridge, /swapKit\(\)\{if\(this\.mode!==`hub`\|\|this\.paused\|\|this\.busy\|\|this\._deploying\)return;/);
  assert.match(ridge, /if\(this\.mode===`hub`\)\{if\(this\._deploying\)return;/);
});

test("focus BODY loss: loading dialog takes/hands focus, HUD body focus to canvas", () => {
  assert.match(ridge, /t\.tabIndex=-1/);
  assert.match(ridge, /this\._bgInert\(!0\),\(this\._deploying&&this\.loadCancelEl\?this\.loadCancelEl:this\.loadEl\)\.focus/); // round 17 cancel takes focus
  assert.match(ridge, /let hadFocus=this\.loadEl\.contains\(document\.activeElement\)/);
  assert.match(index, /Focus BODY loss \(round 12\)/);
  assert.match(index, /if \(hud\.mode === "brief" \|\| overlayOpen\) return;/); // round 17b: deploying rescue when main not inert
  assert.match(index, /document\.activeElement === document\.body/);
});

test("ambush wording: re-press cancels, acted wording truthful, button label follows", () => {
  assert.match(ridge, /Cover ambush cancelled — move, fire, or hold instead\./);
  assert.match(ridge, /cover ambush stays set on \$\{this\.ambush\.x\},\$\{this\.ambush\.y\}\./);
  assert.doesNotMatch(ridge, /Already acted this turn — ambush not set\./);
  assert.match(ridge, /Press B or Cover ambush again to cancel\./);
  assert.match(index, /aria-label="Cover ambush"/); // round 14 stable toggle label
});

test("Maya head versioned URLs kept, migration still excludes Maya", () => {
  // camp + field kits all load versioned; Maya is in both job lists
  assert.match(ridge, /\[`maya`,`Sgt\. Maya`/);
  assert.match(ridge, /\[`maya`,`intact`\],\[`bianca`,`intact`\],\[`luna`,`intact`\],\[`valerie`,`damaged`\],\[`maya`,`damaged`\],\[`bianca`,`damaged`\],\[`luna`,`damaged`\]/);
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
  assert.match(ridge, /!e\.includes\(`maya`\)/);
  assert.match(patches, /Twelfth playtest fix/);
});
