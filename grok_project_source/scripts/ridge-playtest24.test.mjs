// Round 22 loop (Gabriel six-game, three-part per issue):
// eye artifacts (fitHeight bbox incl hair/weapon shrank bodies below
// canon; dead bodyScale removed; Maya head sculpt = Gabriel eye,
// not claimed fixed; Max still absent/Slack-only), precache/SW
// hardening (quoted font url, per-stylesheet font failure, hash
// refs, unquoted HTML attrs, runtime cap vs font subsets,
// canonical ridge URL derived from PRECACHE). creamy-v23.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");

test("creamy-v23, ridge hash in SW + load-ridge, models versioned", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v23-${h}"`));
  assert.match(read("../src/load-ridge.ts"), new RegExp(`20261231-${h}`));
  assert.equal((ridge.match(/\.glb\?v=20261229/g) || []).length, 4);
});

test("fitHeight measures body meshes only (hair/weapon excluded, fallback whole)", () => {
  assert.match(ridge, /fitHeight\(e,t\)\{[\s\S]*?expandByPoint/); // round 23: own-geometry corners
  assert.match(ridge, /hair\|braid\|ponytail/); assert.match(ridge, /shotgun\|sniper\|pistol/);
  assert.match(ridge, /b\.isEmpty\(\)\)&&b\.setFromObject\(e\)/);
  assert.match(ridge, /canonH=\{valerie:1\.753,maya:1\.702,bianca:1\.651,luna:1\.626\}/);
  assert.ok(!/bodyScale/.test(ridge), "dead bodyScale removed");
  assert.ok(!/canonH=\{[^}]*max:/.test(ridge), "Max 6'2 not applied (no Max unit/model in repo)");
});

test("precache: unquoted attrs, hash refs, quoted font urls, per-sheet font failure", () => {
  assert.match(sw, /\(?:src\|href\)=\(\\\/assets/);
  const fn = sw.match(/function resolveAssetRef[\s\S]*?\n}\n/)[0];
  const resolveAssetRef = new Function(`${fn}; return resolveAssetRef;`)();
  assert.equal(resolveAssetRef("./chunk.js#hash"), "/assets/chunk.js");
  assert.equal(resolveAssetRef("./font.woff2?v=2#x"), "/assets/font.woff2?v=2");
  assert.ok(sw.includes('url\\(["\']?(https:'), "quoted font url precached");
  assert.match(sw, /best-effort per stylesheet/);
});

test("SW: runtime cap holds audio+fonts, fonts evict last, ridge URL derived", () => {
  assert.match(sw, /const RUNTIME_CAP = 192;/);
  assert.match(sw, /\[\.\.\.stale, \.\.\.current, \.\.\.fonts\]/);
  assert.match(sw, /const RIDGE_URL = PRECACHE\.find/);
  assert.match(sw, /u\.pathname \+ u\.search === RIDGE_URL/);
  assert.ok(!/u\.search === "\?v=/.test(sw), "no hardcoded canonical ridge query");
});
