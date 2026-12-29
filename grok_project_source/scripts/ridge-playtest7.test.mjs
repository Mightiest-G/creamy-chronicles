// Seventh playtest fixes (Gabriel loop, 2026-12-29): Maya head same-URL
// cache-first forever, double model storage (page cache + SW runtime),
// safe-area insets, audio toggle truth, kit partial arrival, Start-over
// disarm, contrast, paused rAF full renders.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");
const root = read("../src/routes/__root.tsx");
const sw = read("../public/sw.js");

test("Maya model URLs are versioned; other models keep stable cache-first URLs", () => {
  // Camp body + both field kits carry the head-fix version.
  assert.match(ridge, /B\+k\+`\.glb`\+\(k===`maya`\?`\?v=maya-head-20261228`:``\)/);
  assert.match(ridge, /B\+who\+`-`\+kind\+`\.glb`\+\(who===`maya`\?`\?v=maya-head-20261228`:``\)/);
  // Loading-progress keys match the versioned URLs.
  assert.equal(ridge.match(/maya-head-20261228/g).length, 4);
  // Retry separator works on already-versioned URLs; stale unversioned
  // Maya entries are dropped from the page model cache.
  assert.match(ridge, /e\.includes\(`\?`\)\?`&`:`\?`\}retry=/);
  assert.match(ridge, /cache\.delete\(e\.split\(`\?`\)\[0\]\)/);
  assert.match(ridge, /creamy-models-v2/);
});

test("models are stored once: SW runtime skips .glb, audio still cached", () => {
  assert.match(sw, /if \(url\.pathname\.endsWith\("\.glb"\)\) return;/);
  assert.match(sw, /!url\.pathname\.endsWith\("\.glb"\)/); // range path too
  assert.match(sw, /cacheFirst\(request, RUNTIME\)/);
  assert.match(sw, /creamy-models-v2/); // activation still preserves page cache
});

test("safe-area insets: viewport-fit cover + HUD/audio/title padding", () => {
  assert.match(root, /viewport-fit=cover/);
  assert.match(index, /env\(safe-area-inset-top\)/);
  assert.match(index, /env\(safe-area-inset-bottom\)/);
  assert.match(ridge, /right:max\(12px,env\(safe-area-inset-right\)\);bottom:max\(12px,env\(safe-area-inset-bottom\)\)/);
  assert.match(ridge, /padding:max\(24px,env\(safe-area-inset-top\)\)/);
});

test("audio toggles are truthful: no hidden play, fade cannot strand volume", () => {
  assert.match(ridge, /this\.musicOn&&document\.visibilityState!==`hidden`/);
  assert.match(ridge, /window\.clearInterval\(this\._fadeTimer\)/);
  assert.match(ridge, /if\(a\.track===e\)a\.bgm\.volume=\.3/);
  assert.match(ridge, /else a\.bgm\.volume=\.3/);
  // Labels/aria-pressed still read the live preference.
  assert.match(ridge, /b\.textContent=label\+\(get\(\)\?`: On`:`: Off`\),b\.setAttribute\(`aria-pressed`,String\(get\(\)\)\)/);
});

test("kit partial arrival is a partial state, not a full field-kit claim", () => {
  assert.match(ridge, /campKitShown=worn===3\?next:worn===0\?this\.campKitShown:`partial`/);
  assert.match(ridge, /field kit on \$\{.*length\} of 3\./);
  assert.match(index, /hud\.campKit === "partial" \? "mixed"/);
  assert.match(index, /"Field kit \(partial\)"/);
});

test("Start-over confirm disarms on timeout, blur, and choosing Load", () => {
  assert.match(ridge, /armTimer=window\.setTimeout\(disarm,6000\)/);
  assert.match(ridge, /i\.addEventListener\(`blur`,\(\)=>\{if\(armed\)disarm\(\)\}\)/);
  assert.match(ridge, /a\.addEventListener\(`click`,\(\)=>\{if\(armed\)disarm\(\);s&&this\.beginStart\(!1\)\}\)/);
  assert.match(ridge, /disarm=\(\)=>\{armed=!1;window\.clearTimeout\(armTimer\);i\.textContent=`▶ {2}Start Game`/);
});

test("contrast: title note text meets 4.5:1 on the dark background", () => {
  assert.ok(!ridge.includes("color:#777"), "low-contrast #777 gone");
  assert.match(ridge, /font-size:12px;color:#a8a294/);
  const lum = (hex) => {
    const c = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
      .map((x) => (x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4));
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  };
  const ratio = (lum("a8a294") + 0.05) / (lum("12160f") + 0.05);
  assert.ok(ratio >= 4.5, `contrast ${ratio.toFixed(2)}`);
});

test("paused rAF renders once instead of full-scene 60fps; resize repaints", () => {
  // Playtest-8: paused repaint also fires on emit/orbit movement.
  assert.match(ridge, /if\(this\.paused\)\{let moved=!1;try\{moved=!!this\.controls\?\.\update\(\)\}catch\{\}if\(!this\._pausedFrame\|\|moved\)\{this\._pausedFrame=!0;this\.renderer\.render\(this\.scene,this\.camera\)\}this\.raf=requestAnimationFrame\(this\.loop\);return\}this\._pausedFrame=!1;/);
  assert.match(ridge, /resize\(\)\{this\._pausedFrame=!1;/);
  assert.match(ridge, /cancelAnimationFrame\(this\.raf\)/);
});
