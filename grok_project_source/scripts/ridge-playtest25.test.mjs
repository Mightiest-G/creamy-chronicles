// Round 23 loop (Gabriel six-game, three-part per issue): prep/
// fitHeight/precache audit. Creamy v22 was already live, so this
// is a new v23, not a duplicate push. Maya head + Luna look/SMG
// seat remain Gabriel eye verdict; Max 6'2" still Slack-only.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");

test("creamy-v24, ridge hash in SW + load-ridge", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v24-${h}"`));
  assert.match(read("../src/load-ridge.ts"), new RegExp(`20261231-${h}`));
});

test("fitHeight: ancestor-visible, wider exclusions, own geometry only", () => {
  assert.match(ridge, /ponytail\|bun\|wig\|weapon\|rifle\|smg\|shotgun\|sniper\|pistol\|blade\|knife/);
  assert.match(ridge, /hat\|cap\|helmet\|boot\|nude\|areola/);
  assert.match(ridge, /for\(let a=o;a&&a!==e\.parent;a=a\.parent\)if\(!a\.visible\)return/);
  assert.match(ridge, /x\.transparent&&x\.opacity<\.05/);
  assert.match(ridge, /expandByPoint\(new G\(x,y,z\)\.applyMatrix4\(o\.matrixWorld\)\)/);
  assert.ok(!/expandByObject\(o\)/.test(ridge), "excluded/invisible children no longer counted via parent mesh");
});

test("prepField hides nude/areola, shows only matching state, resets transform", () => {
  assert.match(ridge, /prepField\(e,t,n\)\{[\s\S]*?\/nude\|areola\/i\.test\(e\.name\)\|\|\(e\.isMesh/); // round24: material-name aware
  assert.match(ridge, /state_\(underwear\|intact\|damaged\)/);
  assert.match(ridge, /e\.visible=e\.name===`state_`\+n/);
});

test("bodyMesh bakedBody is Valerie-only; plantFeet guards empty bbox", () => {
  assert.match(ridge, /bakedBody\?\.visible&&\(e\.root===this\.campBodies\?\.valerie/);
  assert.match(ridge, /Number\.isFinite\(n\.min\.y\)&&!n\.isEmpty\(\)/);
  assert.match(ridge, /n\.bar\.position\.set\(0,\(\(this\.canonH\[e\]/);
});

test("precache: font &amp;, self-closing slash, /game refs, chunk charset, font stale", () => {
  assert.match(sw, /replace\(\/&amp;\/g, "&"\)/);
  assert.match(sw, /m\[1\]\.replace\(\/\\\/\$\/, ""\)/);
  const fn = sw.match(/function resolveAssetRef[\s\S]*?\n}\n/)[0];
  const resolveAssetRef = new Function(`${fn}; return resolveAssetRef;`)();
  assert.equal(resolveAssetRef("/game/ridge.js?v=1"), "/game/ridge.js?v=1");
  assert.equal(resolveAssetRef("./chunk@2x+1.js"), "/assets/chunk@2x+1.js");
  assert.match(sw, /assets\\\/\(\[\\w\.@%\+-\]\+/);
  assert.ok(sw.includes("fonts\\.(?:googleapis|gstatic)"), "versioned fonts not stale");
});
