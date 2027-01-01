// Round 24 loop (Gabriel six-game, three-part per issue): dist/GLB
// mesh names. Field-kit GLBs ship UNNAMED mesh nodes (verified in
// the intact kits: mesh node name absent, materials luna_intact_mat
// / luna_rifle_mat / tripo_material_<uuid>), so name-based systems
// silently missed them. Maya head + Luna look remain Gabriel eye
// verdict; Max 6'2" still Slack-only, not applied.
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

test("unnamed GLB meshes named from material at load", () => {
  assert.match(ridge, /scene\.traverse\(o=>\{if\(o\.isMesh&&!o\.name\)\{let m=Array\.isArray\(o\.material\)\?o\.material\[0\]:o\.material;o\.name=\(m&&m\.name\)\|\|`body_mesh`\}\}\);return scene;/);
});

test("fitHeight exclusions and nude hide are material-name aware", () => {
  assert.match(ridge, /some\(m=>m&&\/hair\|braid\|ponytail\|bun\|wig\|weapon\|rifle/);
  assert.equal((ridge.match(/some\(m=>m&&\/nude\|areola\/i\.test\(m\.name\|\|``\)\)/g) || []).length, 5,
    "4 installs + prepField hide nude/areola by material name too");
});

test("bodyMesh falls back to largest skinned non-weapon mesh, not root", () => {
  assert.match(ridge, /bodyMesh\(e\)\{[\s\S]*?let best=null,bn=-1;e\.root\.traverse/);
  assert.match(ridge, /o\.isSkinnedMesh&&o\.visible&&!\/weapon\|rifle/);
  assert.match(ridge, /return best\?\?e\.root\}/);
  assert.match(ridge, /bakedBody\?\.visible&&\(e\.root===this\.campBodies\?\.valerie/,
    "round23 Valerie-only bakedBody kept");
});

test("Luna muzzle falls back to RightHand; luna-nude absent; canon kept", () => {
  assert.equal((ridge.match(/getObjectByName\(`prop_story_rifle`\)\?\?[er]\.getObjectByName\(`RightHand`\)/g) || []).length, 2);
  assert.ok(!/luna-nude/.test(ridge), "luna-nude never loaded in normal build");
  assert.match(ridge, /canonH=\{valerie:1\.753,maya:1\.702,bianca:1\.651,luna:1\.626\}/);
  assert.ok(!/canonH=\{[^}]*max:/.test(ridge), "Max 6'2 not applied");
});
