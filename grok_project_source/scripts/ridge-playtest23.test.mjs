// Round 21 loop (Gabriel six-game, three-part per issue):
// precache completeness (single-quote/srcset/query HTML refs),
// CSS frontier (relative url/@import/import resolved vs /assets/),
// font eviction (precache Google Fonts at install, evict last),
// Max character check (absent: no unit/model/canonH entry — the
// 6'2" Max patch stays Slack-only, not applied, not claimed).
// Luna title/status copy regression from round-21 wiring fixed.
// Maya versioned URLs + bundled decoder kept. creamy-v24.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");

test("creamy-v24, ridge hash in SW + load-ridge, Maya kept", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v24-${h}"`));
  assert.match(read("../src/load-ridge.ts"), new RegExp(`20261231-${h}`));
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
});

test("precache: single-quote, srcset and query HTML refs", () => {
  assert.match(sw, /src\|href\)=\["'\]/);
  assert.match(sw, /srcset=\["'\]/);
  assert.match(sw, /precacheFonts\(html\)/);
});

test("CSS frontier: relative url/@import/import resolved, data/external rejected", () => {
  const fn = sw.match(/function resolveAssetRef[\s\S]*?\n}\n/)[0];
  const resolveAssetRef = new Function(`${fn}; return resolveAssetRef;`)();
  assert.equal(resolveAssetRef("./font.woff2"), "/assets/font.woff2");
  assert.equal(resolveAssetRef("../assets/img.png?v=2"), "/assets/img.png?v=2");
  assert.equal(resolveAssetRef("./chunk.css"), "/assets/chunk.css");
  assert.equal(resolveAssetRef("routes-abc.js"), "/assets/routes-abc.js");
  assert.equal(resolveAssetRef("data:image/png;base64,xx"), null);
  assert.equal(resolveAssetRef("https://evil.example/x.js"), null);
  assert.equal(resolveAssetRef("../../etc/passwd.js"), null);
  assert.equal(resolveAssetRef("./notes.txt"), null);
  assert.match(sw, /@import\\s/);
});

test("fonts: precached at install, evicted last in prune", () => {
  assert.match(sw, /fonts\\\.googleapis\\\.com/);
  assert.match(sw, /fonts\\\.gstatic\\\.com/);
  assert.match(sw, /\[\.\.\.stale, \.\.\.current, \.\.\.fonts\]/);
});

test("Max absent (check only); Luna in title + status copy", () => {
  assert.ok(!/id:`max`/.test(ridge), "no Max unit");
  assert.ok(!/max-(?:intact|underwear|damaged|nude)/.test(ridge), "no Max model loaded");
  assert.ok(!/canonH=\{[^}]*max:/.test(ridge), "Max height not applied here");
  assert.match(ridge, /Cpl\. Bianca, and Pvt\. Luna hold the timber line/);
  assert.match(ridge, /Sgt\. Maya, Cpl\. Bianca, and Pvt\. Luna deploy with Valerie/);
  assert.match(ridge, /canonH=\{valerie:1\.753,maya:1\.702,bianca:1\.651,luna:1\.626\}/);
});
