import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const ridge = readFileSync(new URL("../public/game/ridge.js", import.meta.url), "utf8");

test("field kits announce a truthful success/fail count", () => {
  assert.match(ridge, /Field kits are in \(\$\{okKits\} of \$\{all\.length\}\)/);
  assert.match(ridge, /Field kits failed \(0 of \$\{all\.length\}\)/);
  assert.match(ridge, /\$\{failKits\} failed — camp kits stay on for those/);
  assert.doesNotMatch(ridge, /note\(`Field kits are in\.`\)/);
});

test("ambush status is refreshed when set, on enemy turn, and next turn", () => {
  assert.match(ridge, /Cover ambush set on \$\{e\.x\},\$\{e\.y\}\. It fires when an enemy steps there\./);
  assert.match(ridge, /Squad and enemy turn — ambush set on/);
  assert.match(ridge, /Enemy turn — ambush set on/);
  assert.match(ridge, /Your turn\. Ambush still set on/);
  assert.match(ridge, /Cover ambush sprung on \$\{e\.name\}\./);
});

test("reset during an action queues with feedback and can be cancelled", () => {
  assert.match(ridge, /Reset queued — it runs when this action finishes\. Press R again to cancel\./);
  assert.match(ridge, /Queued reset cancelled\./);
  assert.match(ridge, /canReset:this\.mode===`tactics`,resetQueued:!!this\.resetQueued/);
  assert.match(ridge, /Paused — press Esc to resume, then R to reset\./);
});

test("load game re-reads the save, guards re-entry, and keyboard respects title buttons", () => {
  assert.match(ridge, /if\(this\._begun\)return;this\._begun=!0;/);
  assert.match(ridge, /else this\.load\(\);this\.hideTitle\(\)/);
  assert.match(ridge, /Save loaded\. Loyalty \$\{this\.loyalty\}\./);
  assert.match(ridge, /if\(tag===`BUTTON`\)return;if\(e\.code===`Enter`/);
});

test("music and SFX toggles are split, persisted, and SFX-off stops playing sounds", () => {
  assert.match(ridge, /creamy_audio_v1/);
  assert.match(ridge, /Music off\./);
  assert.match(ridge, /Sound effects off\./);
  assert.match(ridge, /for\(let a of this\._au\.active\)a\.pause\(\)/);
  assert.match(ridge, /_sfx\(e,t=\.65,n=0\)\{if\(!this\._au\|\|!this\.sfxOn\)return;/);
});

test("compressed models-v2 loader with retry cap is kept", () => {
  assert.match(ridge, /models-v2\//);
  assert.match(ridge, /var MeshoptDecoder = \(function \(\) \{/); // round 16 bundled, no separate decoder file
  assert.match(ridge, /i>=3/);
});
