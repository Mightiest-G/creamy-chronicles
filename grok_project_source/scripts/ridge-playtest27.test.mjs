// Round 25 loop: body manifest. Verified against live models-v2
// GLBs (all mesh nodes unnamed; material+skinned is identity).
// Round24 any-material matching hid Maya's whole body (areola
// primitive) and excluded Valerie's body from fitHeight (hair
// primitive). Maya head + Luna look remain Gabriel eye verdict;
// Max 6'2" Slack-only; luna-nude never loaded.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (rel) => readFileSync(new URL(rel, import.meta.url), "utf8");
const ridge = read("../public/game/ridge.js");
const sw = read("../public/sw.js");

test("creamy-v25, ridge hash in SW + load-ridge", () => {
  const h = createHash("sha256").update(ridge).digest("hex").slice(0, 8);
  assert.match(sw, new RegExp(`const VERSION = "creamy-v25-${h}"`));
  assert.match(read("../src/load-ridge.ts"), new RegExp(`20270101-${h}`));
});

// Extract the real manifest + classifiers and run them.
const seg = ridge.slice(ridge.indexOf("bodyManifest="), ridge.indexOf("fitHeight(e,t)"));
const Cls = eval(`(class { ${seg} })`);
const c = new Cls();
const mesh = (mats, skinned = true, name = "") => ({
  isMesh: true, isSkinnedMesh: skinned, name,
  material: mats.length === 1 ? { name: mats[0] } : mats.map((n) => ({ name: n })),
});

test("manifest: multi-material bodies are body, never hide/trim", () => {
  // Valerie: BakedMaterial + Hair_strand etc in ONE mesh
  assert.equal(c.bodyRole(mesh(["BakedMaterial.004","Hand_skin_state_underwear","Hair_strand"])), "body");
  // Maya: retopo + areola primitives in ONE mesh — was hidden whole
  assert.equal(c.bodyRole(mesh(["MayaRemakeRetopo","MayaAreola"])), "body");
  assert.equal(c.isHideMesh(mesh(["MayaRemakeRetopo","MayaAreola"])), false);
  assert.equal(c.bodyRole(mesh(["BiancaSkin"])), "body");
  assert.equal(c.bodyRole(mesh(["UnderwearBlack"])), "body");
  assert.equal(c.bodyRole(mesh(["luna_uw_fabric"])), "body");
  assert.equal(c.bodyRole(mesh(["luna_intact_mat"])), "body");
  assert.equal(c.bodyRole(mesh(["luna_damaged_mat"])), "body");
});

test("manifest: hide only sole-nude; weapon/trim/unknown rules", () => {
  assert.equal(c.bodyRole(mesh(["luna_r6_nude_mat"])), "hide");
  assert.equal(c.bodyRole(mesh(["luna_rifle_mat"], false)), "weapon");
  // field-kit body: unknown skinned tripo material = body
  assert.equal(c.bodyRole(mesh(["tripo_material_363cfee3-de70-4efb-8030-01eb6417557d"])), "body");
  assert.equal(c.bodyRole(mesh(["tripo_node_42b72cf2-905b-46c3-8ea4-a9d8226b854f_material"])), "body");
  // standalone weapon: unknown unskinned tripo material = trim/excluded
  assert.equal(c.bodyRole(mesh(["tripo_material_497f0fbf-494f-4bb9-a01d-860c222eb3b8"], false)), "trim");
  assert.equal(c.bodyRole(mesh(["Hair_strand"])), "trim");
  assert.equal(c.bodyRole(mesh([], true, "state_intact")), "body");
});

test("manifest wired into fitHeight, hides, prepField, bodyMesh", () => {
  assert.match(ridge, /fitHeight\(e,t\)\{[^}]*?if\(!o\.isMesh\|\|!this\.isBodyMesh\(o\)\)return;/s);
  assert.equal((ridge.match(/this\.isHideMesh\(e\)&&\(e\.visible=!1\)/g) || []).length, 5,
    "4 installs + prepField");
  assert.match(ridge, /e===_big&&!\/\^state_\/\.test\(e\.name\)&&\(e\.name=`state_`\+n\)/);
  assert.match(ridge, /o\.isSkinnedMesh&&o\.visible&&this\.isBodyMesh\(o\)/);
  assert.ok(!/some\(m=>m&&\/nude\|areola/.test(ridge), "round24 any-material hide gone");
  assert.ok(!/luna-nude/.test(ridge));
  assert.match(ridge, /canonH=\{valerie:1\.753,maya:1\.702,bianca:1\.651,luna:1\.626\}/);
  assert.ok(!/canonH=\{[^}]*max:/.test(ridge), "Max 6'2 not applied");
});
