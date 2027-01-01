// Round 21 (Gabriel: "Check game. If she is not in the game put
// her in"): Pvt. Luna wired as fourth squad member from R2
// models-v2 luna-underwear (camp) + luna-intact/luna-damaged
// (field kits, built-in SMG). luna-nude stays on R2 unloaded:
// canon adult-build-only, live build has no adult gate.
// Also fixes a round-17 // comment with no newline that commented
// out clock..handleTile and made ridge.js unparseable. creamy-v23.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");
const hud = read("../src/routes/index.tsx");
const types = read("../src/game-ridge.d.ts");

test("creamy-v23, ridge hash in SW + load-ridge", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v23-${h}"`));
  assert.match(sw, new RegExp(`/game/ridge\\.js\\?v=20261231-${h}`));
  assert.match(read("../src/load-ridge.ts"), new RegExp(`20261231-${h}`));
});

test("ridge parses: no unterminated // comment eating methods", () => {
  assert.ok(!ridge.includes("places themclock()"));
  for (const m of ["clock()", "beginBattle()", "poseBattle()", "enterCampVisual()", "handleTile(e)"])
    assert.ok(ridge.includes(m), m);
});

test("Luna unit, camp body, field kits, AI turn wired", () => {
  assert.match(ridge, /id:`luna`,name:`Pvt\. Luna`/);
  assert.match(ridge, /luna-underwear/);
  assert.match(ridge, /installLuna\(e\)/);
  assert.match(ridge, /seatLuna\(e\)/);
  assert.match(ridge, /\[`luna`,`intact`\]/);
  assert.match(ridge, /\[`luna`,`damaged`\]/);
  assert.match(ridge, /actSquad\(`luna`,`Pvt\. Luna`/);
  assert.equal((ridge.match(/\[`valerie`,`maya`,`bianca`,`luna`\]/g) || []).length, 11);
  assert.ok(!/luna-nude/.test(ridge), "nude stays unloaded in normal build");
});

test("kit counts are four-squad truthful", () => {
  assert.ok(!/field kit [^`]*of 3/.test(ridge));
  assert.match(ridge, /Field kit on all four \(4 of 4\)/);
  assert.match(hud, /of 4\. Press to swap back/);
  assert.match(hud, /campKitCount === 4/);
});

test("HUD shows Luna HP", () => {
  assert.match(types, /lunaHp: number/);
  assert.match(hud, /Pvt\. Luna/);
  assert.match(ridge, /lunaHp:lunaU\?\.hp/);
});
