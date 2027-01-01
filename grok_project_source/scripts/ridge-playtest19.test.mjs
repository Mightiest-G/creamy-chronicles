// Round 19 (Gabriel loop, 2026-12-30): nav 5xx->cached shell +
// bounded retry + HTML-only shell cache, audio stall deadline
// (not total-download), prune cap truly binds + coalesced,
// precache scans cached chunks to frontier-empty + partial-shell
// cleanup on failed install + optional single short attempt.
// Maya versioned URLs, bundled decoder, kits kept. creamy-v22.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");
const load = read("../src/load-ridge.ts");
test("SW/load hash matches ridge.js, creamy-v22, Maya kept", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v22-${h}"`));
  assert.ok(sw.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok(load.includes(`/game/ridge.js?v=20261231-${h}`));
  assert.ok((ridge.match(/\.glb\?v=20261229/g) || []).length >= 3);
});
test("nav: 5xx serves cached shell, retry bounded, HTML-only cache", () => {
  assert.match(sw, /res\.status >= 500/);
  assert.match(sw, /cachedShell\(\)/);
  assert.match(sw, /timeoutSignal\(NAV_RETRY_TIMEOUT_MS\)/);
  assert.doesNotMatch(sw, /return await fetch\(request\);/);
  assert.match(sw, /includes\("text\/html"\)/);
});
test("audio: stall deadline replaces total-download deadline", () => {
  assert.match(sw, /async function fetchStallGuard/);
  assert.match(sw, /reader\.read\(\)/);
  assert.doesNotMatch(sw, /RUNTIME_TIMEOUT_MS/);
  assert.match(sw, /fetchStallGuard\(request\.url\)/);
});
test("prune: cap binds incl current after stale, coalesced, cap 192", () => {
  assert.match(sw, /RUNTIME_CAP = 192/);
  assert.match(sw, /\[\.\.\.stale, \.\.\.current, \.\.\.fonts\]/);
  assert.match(sw, /pruneInFlight/);
  assert.match(sw, /pruneAgain/);
});
test("precache: scan cached copy, frontier-empty, cleanup, optional short", () => {
  assert.match(sw, /cache\.match\(url\)/);
  assert.doesNotMatch(sw, /precache chunk scan \$\{url\}: \$\{jsRes\.status\}/);
  assert.match(sw, /level < 8/);
  assert.match(sw, /caches\.delete\(SHELL\)/);
  assert.match(sw, /precacheOne\(cache, url, true\)/);
  assert.match(sw, /woff2\|woff\|json\|png\|svg/);
});
test("shell store: only canonical query URLs stored", () => {
  assert.match(sw, /canonicalShell/);
  assert.match(sw, /u\.pathname \+ u\.search === RIDGE_URL/); // round 22: derived, not hardcoded
  assert.match(sw, /url\.pathname\.endsWith\("\.glb"\)\) return;/);
});
