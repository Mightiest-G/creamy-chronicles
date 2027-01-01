// Round 20 (Gabriel loop, three-part process): precache stall
// deadline (not total), CSS frontier + fail-closed depth cap, nav
// root-doc-only shell cache, prune fonts not stale, range retry
// variants not stored, dist _headers sw no-cache. creamy-v25.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");
test("creamy-v25, ridge hash + Maya kept", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v25-${h}"`));
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
});
test("precache: stall deadline, CSS frontier, depth fail-closed", () => {
  assert.match(sw, /fetchStallGuard\(url, init\)/);
  assert.match(sw, /js\|css/); // r21 frontier regex (query-safe), was endsWith(".css")
  assert.match(sw, /url\\\(/);
  assert.match(sw, /frontier exceeds scan depth/);
  assert.match(sw, /level < 8/);
});
test("nav: only unredirected root doc becomes shell", () => {
  assert.match(sw, /isRootDoc/);
  assert.match(sw, /!res\.redirected/);
  assert.match(sw, /reqUrl\.pathname === "\/"/);
});
test("prune: unversioned fonts not stale; range retry not stored", () => {
  assert.match(sw, /\[\\?&\]\?v=|stale = keys\.filter/);
  assert.match(sw, /unversioned entries \(Google Fonts/);
  assert.ok((sw.match(/retry=/g) || []).length >= 2);
});
test("dist headers source: sw.js no-cache", () => {
  assert.match(read("../public/_headers"), /\/sw\.js\n {2}cache-control: no-cache/);
});
