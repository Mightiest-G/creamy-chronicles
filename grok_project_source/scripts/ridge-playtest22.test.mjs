// Round 22 heights: canon story heights camp+battle. creamy-v24.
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

test("canon heights normalized camp and field", () => {
  assert.match(ridge, /canonH=\{valerie:1\.753,maya:1\.702,bianca:1\.651,luna:1\.626\}/);
  assert.match(ridge, /fitHeight\(e,this\.canonH\.valerie\)/);
  assert.match(ridge, /fitHeight\(e,this\.canonH\.maya\)/);
  assert.match(ridge, /fitHeight\(e,this\.canonH\.bianca\)/);
  assert.match(ridge, /fitHeight\(e,this\.canonH\.luna\)/);
  assert.match(ridge, /fitHeight\(e,this\.canonH\[t\]\?\?1\.7\)/);
  assert.ok(!/bodyScale\(t,n\)/.test(ridge));
});
