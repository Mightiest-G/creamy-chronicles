import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const index = read("../src/routes/index.tsx");

test("kit toggle label flips only after a kit is actually worn", () => {
  // Desired wear (campWear) may be requested before the field kits land;
  // the HUD label/aria-pressed read campKitShown, which only moves when
  // wearField actually put a kit on somebody. Seventh playtest: partial
  // wear is its own "partial" state — the label claims field kit only
  // when all three wear it.
  assert.match(ridge, /campKitShown=`underwear`;/);
  assert.match(ridge, /this\.campKitShown=inKit===3\?`intact`:inKit===0\?`underwear`:`partial`;/); // round 9 actual count
  assert.match(ridge, /campKit:this\.campKitShown\?\?this\.campWear/);
  assert.doesNotMatch(ridge, /campKit:this\.campWear/);
  // A kit arriving after the request updates the shown state then, and re-emits.
  assert.match(ridge, /this\.wearField\(who,`intact`\)&&\(this\.campKitShown=n===3\?`intact`:`partial`/); // round 16 arrival count
  assert.match(ridge, /this\.campKitShown=worn===3\?`intact`:worn===0\?`underwear`:`partial`;this\.enterCampVisual\(\)/);
  // Returning to camp resets the shown kit with the desired one.
  assert.match(ridge, /this\.campWear=`underwear`,this\.campKitShown=`underwear`,this\.campKitTarget=`underwear`,this\.mode=`hub`/);
});

test("mobile instructions speak touch, not only keyboard", () => {
  // HUD help line swaps by pointer type.
  assert.match(index, /\[@media\(pointer:coarse\)\]:inline">Touch: tap a green tile to move, a red tile to fire/);
  assert.match(index, /Keys in camp: T talk/); // round 15 mode-specific help
  assert.match(index, /Tap a tile to move or fire, drag to orbit, pinch to zoom/);
  // Title screen and in-game prompts name tap alongside keys/click.
  assert.match(ridge, /Touch: tap a tile to move or fire, tap the buttons to act, drag to orbit, pinch to zoom\. Keyboard: T talk/);
  assert.match(ridge, /Choose the ambush tile — tap or click it, or arrow keys and Enter\./);
  assert.match(ridge, /Valerie is here\. Tap another tile, or arrow keys choose a tile/);
});
