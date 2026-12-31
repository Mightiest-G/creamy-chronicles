import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const root = read("../src/routes/__root.tsx");
const sw = read("../public/sw.js");
const loadRidge = read("../src/load-ridge.ts");

test("identity is Creamy Chronicles, Forest Ridge is the location", () => {
  assert.match(root, /APP_NAME = "Creamy Chronicles"/);
  assert.match(index, />Creamy Chronicles<\/p>/);
  assert.match(index, /Forest Ridge · Camp/);
  assert.match(ridge, /r\.textContent=`Creamy Chronicles`/);
  assert.match(ridge, /Forest Ridge · A short tactics slice/);
  assert.match(ridge, /Creamy Chronicles title screen — Forest Ridge camp/);
  assert.doesNotMatch(ridge, /r\.textContent=`Forest Ridge`/);
});

test("camp kit swap announces after load and bodies match campWear", () => {
  assert.match(ridge, /Field kit 0 of 4 — kits are still loading, camp clothes stay on/); // round 9 count
  assert.match(ridge, /Field kit is on all four\./);
  assert.match(ridge, /wearField\(id,`intact`\)&&worn\+\+/);
  assert.match(ridge, /enterCampVisual\(\)\{if\(this\.mode!==`tactics`\)\{for\(let id of\[`valerie`,`maya`,`bianca`,`luna`\]\)this\.wearField\(id,this\.campWear/);
  assert.match(ridge, /this\.campWear=`underwear`,this\.campKitShown=`underwear`,this\.campKitTarget=`underwear`,this\.mode=`hub`/);
});

test("brief Enter/Space with no save never claims a save loaded", () => {
  assert.match(ridge, /this\.beginStart\(!this\._hasSave\(\)\)/);
  assert.match(ridge, /let noSave=!e&&!this\._hasSave\(\),fresh=e\|\|noSave/);
  assert.match(ridge, /No save yet — new game started\./);
});

test("service worker precaches shell, runtime-caches R2, and is registered", () => {
  assert.match(sw, /addEventListener\("install"/);
  assert.match(sw, /addEventListener\("fetch"/);
  assert.match(sw, /skipWaiting/);
  assert.match(sw, /clients\.claim/);
  assert.match(sw, /\.r2\.dev/);
  assert.match(index, /\.register\("\/sw\.js", \{ updateViaCache: "none" \}\)/);
  // precached ridge version must match the loader's version
  const v = loadRidge.match(/ridge\.js\?v=([\w-]+)/)[1];
  assert.ok(sw.includes(`/game/ridge.js?v=${v}`), `sw precaches ridge ${v}`);
});

test("deploy double-click cannot start two battles", () => {
  assert.match(ridge, /deploy\(\)\{if\(this\.paused\|\|this\.busy\|\|this\._deploying\|\|this\.ended!==`none`\)return;/);
  assert.match(ridge, /canHub:this\.mode===`hub`&&!this\.busy&&!this\.paused&&!this\._deploying/);
});

test("C returns to camp from pause and ended overlays", () => {
  assert.match(ridge, /if\(this\.paused\)\{if\(e\.code===`KeyC`&&this\.mode===`tactics`\)this\.camp\(\);/);
  assert.match(ridge, /if\(this\.ended!==`none`\)\{if\(e\.code===`KeyC`\)this\.camp\(\);/);
});

test("talk loyalty is capped", () => {
  assert.match(ridge, /gain=this\.loyalty>=5\?0:/);
  assert.match(ridge, /talk has taken it as far as it goes; deploy to earn more/);
});

test("audio buttons are 44px and dispose tears audio/timers/overlays down", () => {
  assert.match(ridge, /min-height:44px;min-width:44px/);
  assert.match(ridge, /this\._audioWrap=wrap/);
  assert.match(ridge, /window\.clearInterval\(this\.musicTimer\)/);
  assert.match(ridge, /this\._audioWrap\?\.remove\(\)/);
  assert.match(ridge, /this\._au\.bgm\.pause\(\)/);
});

test("loading percent counts partial files and settles on failure too", () => {
  assert.match(ridge, /this\._loadParts\[e\]=Math\.max\(this\._loadParts\[e\]\|\|0,frac\)/); // round 10 monotonic
  assert.match(ridge, /this\.bumpLoad\(B\+k\+`\.glb\?v=20261229`\)/); // round 10: all models versioned
  assert.match(ridge, /\.finally\(\(\)=>this\.bumpLoad\(B\+who\+`-`\+kind\+`\.glb\?v=20261229`\)\)/);
  assert.doesNotMatch(ridge, /this\.bumpLoad\(\),ok\(g\.scene\)/);
});

test("status messages queue; announcements are immediate (fourth playtest)", () => {
  assert.match(ridge, /Object\.defineProperty\(this,`status`/);
  assert.match(ridge, /_setStatus\(v\)/);
  assert.match(ridge, /this\._statusQ\.push\(v\)/);
  // The 1.6s-per-message announce queue lagged stale; notes now announce
  // immediately, batching only same-moment lines.
  assert.match(ridge, /let joined=this\._announceBatch\.join/); // round 15 re-announce flip
  assert.doesNotMatch(ridge, /this\._announceQ\.push\(e\)/);
});
