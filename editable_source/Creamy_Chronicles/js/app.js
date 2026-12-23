import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { attachMeshyCharacter } from "./meshy_mixer.js";
import {
  CELL, COLS, ROWS, TILE,
  makeBoard, idx, inBounds, worldOf, manhattan,
  moveFlood, behindCover, coverAgainst, hitChance, defaultUnits, living, enemyTurnPlan,
} from "./tactics.js?v=30"; // Oct 18: versioned so a cached tactics.js is not reused

const STATES_URL = "./assets/char/char_valerie_all.glb";
// 18+ nude (Tripo r9) is NOT in the served folder: start.py sends it only with the token from /adult/unlock.
const NUDE_URL = "./adult/char_valerie_nude.glb";
// Default is the live B22 install. ?bianca=b24 (or b23) is a temporary test route; it does not replace the live file.
const _biancaQ = new URLSearchParams(location.search).get("bianca");
const BIANCA_NUDE_URL = (_biancaQ === "b24")
  ? "./adult/char_bianca_nude_b24.glb"
  : (_biancaQ === "b23")
    ? "./adult/char_bianca_nude_b23.glb"
    : "./adult/char_bianca_nude.glb";
// F4b/F4c/F4d test routes only. There is no live char_maya_nude.glb; ?maya=m12 is the F4d walking M12 ref (old m12 GLB left intact).
const _mayaQ = new URLSearchParams(location.search).get("maya");
const MAYA_NUDE_URLS = {
  f4a: "./adult/char_maya_nude_f4a.glb",
  f3y: "./adult/char_maya_nude_f3y.glb",
  m12: "./adult/char_maya_nude_m12_f4d.glb",
  f4c: "./adult/char_maya_nude_f4c.glb",
  f4d: "./adult/char_maya_nude_f4d.glb",
  f4e: "./adult/char_maya_nude_f4e.glb",
  f4f: "./adult/char_maya_nude_f4f.glb",
  f4g: "./adult/char_maya_nude_f4g.glb",
  f4h: "./adult/char_maya_nude_f4h.glb",
  g1: "./adult/char_maya_nude_g1.glb",
  g2: "./adult/char_maya_nude_g2.glb",
  g3: "./adult/char_maya_nude_g3.glb",
  g4: "./adult/char_maya_nude_g4.glb",
  g5: "./adult/char_maya_nude_g5.glb",
  g6: "./adult/char_maya_nude_g6.glb",
};
// G6 live install (Dec 8 2026, Gabriel OK 6:01 PM): Maya's live nude model = ./adult/char_maya_nude.glb (compressed G6).
// ?maya=<route> still selects a test file; with no ?maya= the Maya button loads the live file (like Bianca's default).
const MAYA_NUDE_URL = MAYA_NUDE_URLS[_mayaQ] || "./adult/char_maya_nude.glb";
// Luna 300k-bundle pilot (Dec 8 2026) — TEST routes only, not a live install.
// ?luna=intact|damaged load public test GLBs; ?luna=underwear|nude are 18+ gated (private/adult, token).
const _lunaQ = new URLSearchParams(location.search).get("luna");
const LUNA_URLS = {
  intact: { url: "./assets/char/test/char_luna_intact_test.glb", adult: false },
  damaged: { url: "./assets/char/test/char_luna_damaged_test.glb", adult: false },
  underwear: { url: "./adult/char_luna_underwear_test.glb", adult: true },
  nude: { url: "./adult/char_luna_nude_test.glb", adult: true },
};
const LUNA_ROUTE = LUNA_URLS[_lunaQ] || null;
const LUNA_FIT_H = 1.85 * (1.63 / 1.75); // lore 1.63 m vs Valerie 1.75 m, in the game's 1.85 m tile scale
const KITS = {
  intact: { state: "state_intact", label: "Intact" },
  damaged: { state: "state_damaged", label: "Damaged" },
  bible: { state: "state_damaged", label: "Damaged" }, // Oct 18: no bible variant in the GLB; button hidden, old saves map to damaged
  underwear: { state: "state_underwear", label: "Underwear" },
  nude: { state: "state_nude", label: "Nude" }, // gated: only from the adult file (adultOn() + 18+ confirm)
};

const SAVE_KEY = "creamy_chronicles_slice_v1";
const LOYALTY_MAX = 5; // GDD: loyalty 0-5

const statusEl = document.getElementById("status");
const logEl = document.getElementById("log");
const pctEl = document.getElementById("pct");
const hpFill = document.getElementById("hp-fill");
const hpBar = document.getElementById("hp-bar");
const hpLabel = document.getElementById("hp-label");
const loyaltyEl = document.getElementById("loyalty");
const turnEl = document.getElementById("turn-label");
const modeLabel = document.getElementById("mode-label");

function log(msg) {
  const top = logEl.firstElementChild;
  if (top && top.dataset.base === msg) {   // identical consecutive message: collapse into "×N"
    const n = Number(top.dataset.n || 1) + 1;
    top.dataset.n = String(n);
    top.textContent = msg + " ×" + n;
    return;
  }
  const row = document.createElement("div");
  row.textContent = msg;
  row.dataset.base = msg;
  row.dataset.n = "1";
  logEl.prepend(row);
  while (logEl.children.length > 24) logEl.lastChild.remove();
}

function clearLog() {
  logEl.replaceChildren();
}

let battleOver = null; // null | "win" | "lose"
let epoch = 0; // bumped by setMode(); timers/tweens from an older board are ignored
function later(fn, ms) {
  const e = epoch;
  return setTimeout(() => { if (e === epoch) fn(); }, ms);
}
function showOverlay(result) {
  const ov = document.getElementById("overlay");
  if (!ov) return;
  document.getElementById("overlay-title").textContent = result === "win" ? "Victory" : "Defeat";
  document.getElementById("overlay-text").textContent = result === "win"
    ? "Forest Ridge is clear. Loyalty +1."
    : "Capt. Valerie is down. Fall back to camp to recover.";
  ov.dataset.result = result;
  ov.hidden = false;
}
function hideOverlay() {
  const ov = document.getElementById("overlay");
  if (ov) ov.hidden = true;
}
function endBattle(result) {
  if (battleOver) return;
  battleOver = result;
  phase = "over";
  busy = false;
  pendingAmbush = false;
  if (typeof paintRanges === "function") paintRanges();
  setTimeout(() => { if (battleOver === result && mode === "tactics") showOverlay(result); }, 700);
}

// Fit the tactics board into the screen area not covered by HUD panels.
let lastFreeRect = null;
function freeRects() {
  const out = [freeRectAbove()];
  const top = document.getElementById("top").getBoundingClientRect();
  const vis = (id) => {
    const el = document.getElementById(id);
    const b = el && el.getBoundingClientRect();
    return b && b.height > 0 && getComputedStyle(el).display !== "none" ? b : null;
  };
  const hud = vis("hud"), lg = vis("log");
  const l = hud ? hud.right + 8 : 0, r = lg ? lg.left - 8 : innerWidth;
  if (r - l >= 220) out.push({ l, t: top.bottom + 8, r, b: innerHeight - 8 });
  return out;
}
function freeRect() {
  return lastFreeRect || freeRectAbove();
}
function freeRectAbove() {
  const r = { l: 0, t: 0, r: innerWidth, b: innerHeight };
  const top = document.getElementById("top").getBoundingClientRect();
  r.t = Math.max(r.t, top.bottom + 8);
  let bottom = innerHeight;
  for (const id of ["hud", "log"]) {
    const el = document.getElementById(id);
    const b = el && el.getBoundingClientRect();
    if (b && b.height > 0 && getComputedStyle(el).display !== "none") bottom = Math.min(bottom, b.top - 8);
  }
  r.b = bottom;
  if (r.b - r.t < 160) r.b = Math.min(innerHeight, r.t + 160); // never collapse to nothing on tiny screens
  return r;
}
function frameTactics() {
  if (mode !== "tactics") return;
  let best = null;
  for (const fr of freeRects()) {
    const res = frameInRect(fr);
    if (!best || res.d < best.d) best = { ...res, fr };
  }
  lastFreeRect = best.fr;
  controls.maxDistance = Math.max(22, best.d + 1);
  camera.position.copy(best.target).addScaledVector(best.dir, best.d);
  controls.target.copy(best.target);
  controls.update();
}
function frameInRect(fr) {
  const corners = [];
  const hx = (COLS / 2) * CELL, hz = (ROWS / 2) * CELL;
  for (const x of [-hx, hx]) for (const z of [-hz, hz]) for (const y of [0, 1.6]) corners.push(new THREE.Vector3(x, y, z));
  const dir = new THREE.Vector3(0, 10.5, 10.5).normalize();
  const target = new THREE.Vector3(0, 0, 0.3);
  const proj = (d) => {
    camera.position.copy(target).addScaledVector(dir, d);
    camera.lookAt(target);
    camera.updateMatrixWorld(true);
    let l = 1e9, t = 1e9, r = -1e9, b = -1e9;
    for (const c of corners) {
      const p = c.clone().project(camera);
      const sx = (p.x + 1) / 2 * innerWidth, sy = (1 - p.y) / 2 * innerHeight;
      l = Math.min(l, sx); r = Math.max(r, sx); t = Math.min(t, sy); b = Math.max(b, sy);
    }
    return { l, t, r, b };
  };
  let d = 14;
  for (let it = 0; it < 6; it++) {
    let lo = 4, hi = 60;
    for (let k = 0; k < 30; k++) {
      const m = (lo + hi) / 2, bb = proj(m);
      if (bb.r - bb.l <= fr.r - fr.l - 16 && bb.b - bb.t <= fr.b - fr.t - 16) hi = m; else lo = m;
    }
    d = hi;
    const bb = proj(d);
    // pan so the board's screen box is centred in the free rect
    const dxPx = (fr.l + fr.r) / 2 - (bb.l + bb.r) / 2, dyPx = (fr.t + fr.b) / 2 - (bb.t + bb.b) / 2;
    const wpp = 2 * d * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) / innerHeight;
    const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
    const up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
    target.addScaledVector(right, -dxPx * wpp);
    target.addScaledVector(new THREE.Vector3(up.x, 0, up.z).normalize(), dyPx * wpp / Math.max(0.3, Math.sin(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)))));
  }
  d = Math.min(d, 40); // Oct 18: was capped at the orbit max (22), which cut off the board edges on narrow portrait screens
  return { d, target, dir };
}

function setStatus(text, err = false) {
  statusEl.textContent = text;
  statusEl.classList.toggle("error", err);
}

function loadSave() {
  try {
    return JSON.parse(localStorage.getItem(SAVE_KEY) || "{}");
  } catch {
    return {};
  }
}

function writeSave(patch) {
  const cur = Object.assign({ loyalty: 0, kit: "intact", talks: 0 }, loadSave(), patch);
  localStorage.setItem(SAVE_KEY, JSON.stringify(cur));
  return cur;
}

const save = Object.assign({ loyalty: 0, kit: "intact", talks: 0 }, loadSave());
save.loyalty = Math.max(0, Math.min(LOYALTY_MAX, Number(save.loyalty) || 0));
loyaltyEl.textContent = String(save.loyalty);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x151820);
scene.fog = new THREE.Fog(0x151820, 14, 32);

const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.08, 80);
camera.position.set(2.6, 1.9, 4.4);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, innerWidth < 800 ? 1.25 : 2));
renderer.setSize(innerWidth, innerHeight);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.set(0, 0.95, 0);
controls.maxPolarAngle = Math.PI * 0.49;
controls.minDistance = 2.2;
controls.maxDistance = 22;
controls.update();

scene.add(new THREE.HemisphereLight(0xdde6ff, 0x2a241c, 1.05));
const sun = new THREE.DirectionalLight(0xfff2dd, 1.35);
sun.position.set(6, 10, 5);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.bias = -0.0005;
sun.shadow.normalBias = 0.03;
scene.add(sun);

const loader = new GLTFLoader();
const clock = new THREE.Clock();
const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();

let mode = "hub";
let board = makeBoard();
let units = defaultUnits();
let valerieRoot = null;
let valerieHook = null;
let valerieKit = "intact";
const enemyMeshes = new Map();
let gridGroup = null;
let markerGroup = null;
let selected = null;
let phase = "player"; // player | enemy
let valerieMoved = false;
let valerieActed = false;
let ambushTile = null;
let busy = false;

const locInput = { x: 0, z: 0, run: false, attack: false, hurt: false, aim: false };
let rifleTemplate = null;
let valerieLoad = null;
let lastShot = null;
let lastMove = null;
// Tactics readability: ground ring + rim light that follow Valerie.
const valerieRing = new THREE.Mesh(
  new THREE.RingGeometry(0.38, 0.5, 40),
  new THREE.MeshBasicMaterial({ color: 0x7dd8ff, transparent: true, opacity: 0.85, side: THREE.DoubleSide, depthWrite: false })
);
valerieRing.rotation.x = -Math.PI / 2;
valerieRing.visible = false;
scene.add(valerieRing);
const valerieRim = new THREE.PointLight(0xcfeaff, 7, 4.5);
valerieRim.visible = false;
scene.add(valerieRim);
let damageSwapLock = false;
// R10 polish (f): soft camp-only key + rim on Valerie so the black outfit, face and gear read at night.
const campKey = new THREE.SpotLight(0xffe6cc, 34, 9, 0.42, 0.9, 2);
const campRim = new THREE.PointLight(0xbfd8ff, 9, 5, 2);
campKey.visible = campRim.visible = false;
scene.add(campKey, campKey.target, campRim);

function clearGroup(g) {
  if (!g) return;
  scene.remove(g);
  g.traverse((n) => {
    if (n.geometry) n.geometry.dispose();
    if (n.material) {
      if (Array.isArray(n.material)) n.material.forEach((m) => m.dispose());
      else n.material.dispose();
    }
  });
}

function fitValerieToTile() {
  if (!valerieRoot) return;
  const body = valerieRoot.getObjectByName("state_" + (valerieKit === "bible" ? "damaged" : valerieKit))
    || valerieRoot.getObjectByName("state_intact")
    || valerieRoot.getObjectByName("char_bianca_nude")
    || valerieRoot;
  const rifle = findRifle(valerieRoot);
  if (rifle) rifle.visible = false;
  body.updateWorldMatrix(true, true);
  const box = new THREE.Box3().setFromObject(body);
  const size = new THREE.Vector3();
  box.getSize(size);
  const height = size.y || 1;
  const footprint = Math.max(size.x, size.z) || 1;
  const targetH = valerieRoot.userData.fitH || 1.85; // per-character height (Luna test route); Valerie/Bianca/Maya stay 1.85
  const targetFoot = CELL * 0.55;
  // Height only: the A-pose/rifle footprint used to shrink her (targetFoot kept for reference).
  void targetFoot; void footprint;
  const factor = targetH / height;
  if (factor > 0 && Number.isFinite(factor) && Math.abs(factor - 1) > 0.04) {
    valerieRoot.scale.multiplyScalar(factor);
  }
  if (rifle) rifle.visible = true;
  valerieRoot.updateWorldMatrix(true, true);
  const foot = new THREE.Box3().setFromObject(body);
  valerieRoot.position.y -= foot.min.y;
  valerieRoot.userData.groundY = valerieRoot.position.y;
  log("Fit to tile " + CELL + " m.");
}

function placeValerieOnTile(x, y, faceX, faceZ) {
  if (!valerieRoot) return;
  const w = worldOf(x, y);
  const groundY = valerieRoot.userData.groundY || 0;
  valerieRoot.position.set(w.x, groundY, w.z);
  if (faceX != null) valerieRoot.rotation.y = Math.atan2(faceX, faceZ);
}

function showState(kitKey) {
  if (kitKey === "nude" && !(valerieRoot && valerieRoot.userData.nudeFile)) kitKey = "intact"; // the outfits file has no nude; nude only from the gated file
  const kit = KITS[kitKey] || KITS.intact;
  if (!valerieRoot) return;
  const meshes = [];
  valerieRoot.traverse((n) => {
    if (n.isMesh && n.name && n.name.startsWith("state_")) meshes.push(n);
  });
  if (!meshes.length) {
    // Standalone character file (e.g. Bianca B22): no state_* variants; leave meshes visible.
    valerieKit = kitKey;
    document.querySelectorAll("[data-kit]").forEach((b) => {
      b.classList.toggle("active", b.dataset.kit === kitKey);
    });
    document.querySelectorAll("[data-char]").forEach((b) => {
      const cur = valerieRoot.userData.lunaFile ? "luna" : valerieRoot.userData.mayaFile ? "maya" : valerieRoot.userData.biancaFile ? "bianca" : "";
      b.classList.toggle("active", b.dataset.char === cur);
    });
    const who = valerieRoot.userData.lunaFile ? "Pvt. Luna" : valerieRoot.userData.mayaFile ? "Maya" : valerieRoot.userData.biancaFile ? "Cpl. Bianca" : "Capt. Valerie";
    const hpL = document.getElementById("hp-label");
    if (hpL) hpL.textContent = who;
    setStatus(valerieRoot.userData.lunaFile ? "Luna (" + valerieRoot.userData.lunaRoute + ", test) shown."
      : (kitKey === "maya" || valerieRoot.userData.mayaFile) ? "Maya nude (18+) shown."
      : (kitKey === "bianca" || valerieRoot.userData.biancaFile) ? "Bianca nude (18+) shown." : "Character shown.");
    seatRifle(valerieRoot);
    return;
  }
  let shown = 0;
  for (const n of meshes) {
    // multi-primitive states (nude: skin + skin_fill) load as "<state>_<n>" child meshes
    const on = n.name === kit.state || (n.name.startsWith(kit.state + "_") && !/^state_(intact|damaged|underwear|nude)$/.test(n.name));
    n.visible = on;
    if (on) shown += 1;
  }
  if (!shown) {
    meshes[0].visible = true;
    log("Unknown state " + kit.state + ", left " + meshes[0].name + " on.");
  }
  valerieKit = kitKey === "bible" ? "damaged" : kitKey;
  document.querySelectorAll("[data-kit]").forEach((b) => {
    b.classList.toggle("active", b.dataset.kit === kitKey);
  });
  document.querySelectorAll("[data-char]").forEach((b) => b.classList.remove("active"));
  const hpL = document.getElementById("hp-label");
  if (hpL) hpL.textContent = "Capt. Valerie";
  setStatus(kit.label + " shown.");
  log("State → " + kit.label);
  seatRifle(valerieRoot);
}

async function loadValerie(kitKey) {
  kitReq += 1; // the latest kit request wins (a slow nude load must not override a later pick)
  if (kitKey === "nude" && !adultOn()) kitKey = "intact"; // setting off: never load or show a nude state
  if (kitKey === "nude") return loadNude();
  if (valerieRoot && (valerieRoot.userData.nudeFile || valerieRoot.userData.lunaFile) && mainVal) swapValerie(mainVal);
  const kit = KITS[kitKey] || KITS.intact;
  if (valerieRoot && valerieRoot.userData.statesFile) {
    showState(kitKey);
    writeSave({ kit: kitKey });
    setStatus(kit.label + " on the shared skeleton.");
    return;
  }
  setStatus("Loading Valerie states…");
  // One shared in-flight load: a Deploy click during the boot load used to start a second
  // load whose late setMode("hub") wiped the tactics grid (no green tiles on turn 1).
  if (!valerieLoad) {
    valerieLoad = new Promise((resolve, reject) => {
      loader.load(STATES_URL, resolve, undefined, reject);
    });
  }
  const gltf = await valerieLoad;
  if (valerieRoot && valerieRoot.userData.statesFile) {
    showState(kitKey);
    writeSave({ kit: kitKey });
    return;
  }
  if (valerieRoot) scene.remove(valerieRoot);
  gltf.scene.traverse((n) => {
    if (n.isMesh) {
      n.castShadow = true;
      n.receiveShadow = true;
      n.frustumCulled = false;
    }
  });
  scene.add(gltf.scene);
  valerieRoot = gltf.scene;
  valerieRoot.userData.statesFile = true;
  valerieHook = gltf.animations && gltf.animations.length ? attachMeshyCharacter(gltf, locInput) : null;
  if (valerieHook) log("Clips: " + valerieHook.clipNames.join(", "));
  showState(kitKey);
  fitValerieToTile();
  attachRifle(valerieRoot);
  addMuzzle(valerieRoot);
  mainVal = { root: valerieRoot, hook: valerieHook };
  writeSave({ kit: kitKey });
  setStatus(kit.label + " ready.");
  log("States loaded: intact, damaged, underwear.");
}

// ---- 18+ gate (adult content setting, OFF by default) ----
let mainVal = null; // { root, hook } of the outfits file
let nudeLoad = null; // in-flight / cached { root, hook } of the gated nude file
let kitReq = 0;
function adultOn() { return loadSave().adultContent === true; }
function addMuzzle(root) {
  const rifle = findRifle(root);
  if (rifle && !rifle.getObjectByName("muzzle")) {
    const muzzle = new THREE.Object3D();
    muzzle.name = "muzzle";
    muzzle.position.set(0.45, 0, 0);
    rifle.add(muzzle);
  }
}
function swapValerie(v) {
  const prev = valerieRoot;
  if (prev === v.root) return;
  if (prev) {
    v.root.position.set(prev.position.x, v.root.userData.groundY || 0, prev.position.z);
    v.root.rotation.y = prev.rotation.y;
    scene.remove(prev);
  }
  scene.add(v.root);
  valerieRoot = v.root;
  valerieHook = v.hook;
}
async function loadNude() {
  if (!mainVal) { await loadValerie("intact"); kitReq += 1; } // outfits file first (shared boot path)
  const req = kitReq;
  setStatus("Loading 18+ content…");
  if (!nudeLoad) {
    nudeLoad = (async () => {
      const r = await fetch("./adult/unlock", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirm18: adultOn() }) });
      if (!r.ok) throw new Error("18+ content is not available from this server (" + r.status + "). Start the game with start.py.");
      const { token } = await r.json();
      const l = new GLTFLoader();
      l.setRequestHeader({ "X-Adult-Token": token });
      const gltf = await l.loadAsync(NUDE_URL);
      gltf.scene.traverse((n) => {
        if (n.isMesh) { n.castShadow = true; n.receiveShadow = true; n.frustumCulled = false; }
      });
      gltf.scene.userData.nudeFile = true;
      return { root: gltf.scene, hook: gltf.animations && gltf.animations.length ? attachMeshyCharacter(gltf, locInput) : null, fitted: false };
    })();
    nudeLoad.catch(() => { nudeLoad = null; });
  }
  let v;
  try {
    v = await nudeLoad;
  } catch (err) {
    log(String(err.message || err));
    if (req !== kitReq) return;
    return loadValerie("intact");
  }
  if (req !== kitReq) return; // another kit was picked while the nude file loaded
  if (!adultOn()) return loadValerie("intact"); // setting switched off while loading
  swapValerie(v);
  valerieKit = "nude";
  showState("nude");
  if (!v.fitted) {
    v.fitted = true;
    const x = v.root.position.x, z = v.root.position.z;
    fitValerieToTile();
    attachRifle(v.root);
    addMuzzle(v.root);
    v.root.position.x = x; v.root.position.z = z;
  }
  writeSave({ kit: "nude" });
  setStatus("Nude (18+) ready.");
}
let biancaLoad = null; // in-flight / cached { root, hook } of the gated Bianca file
async function loadBianca() {
  if (!adultOn()) return openAdultGate();
  kitReq += 1;
  const req = kitReq;
  setStatus("Loading Bianca (18+)…");
  if (!biancaLoad) {
    biancaLoad = (async () => {
      const r = await fetch("./adult/unlock", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirm18: adultOn() }) });
      if (!r.ok) throw new Error("18+ content is not available from this server (" + r.status + "). Start the game with start.py.");
      const { token } = await r.json();
      const l = new GLTFLoader();
      l.setRequestHeader({ "X-Adult-Token": token });
      const gltf = await l.loadAsync(BIANCA_NUDE_URL);
      gltf.scene.traverse((n) => {
        if (n.isMesh) { n.castShadow = true; n.receiveShadow = true; n.frustumCulled = false; }
      });
      gltf.scene.userData.nudeFile = true;
      gltf.scene.userData.biancaFile = true;
      return { root: gltf.scene, hook: gltf.animations && gltf.animations.length ? attachMeshyCharacter(gltf, locInput) : null, fitted: false };
    })();
    biancaLoad.catch(() => { biancaLoad = null; });
  }
  let v;
  try {
    v = await biancaLoad;
  } catch (err) {
    log(String(err.message || err));
    if (req !== kitReq) return;
    return loadValerie("intact");
  }
  if (req !== kitReq) return;
  if (!adultOn()) return loadValerie("intact");
  swapValerie(v);
  valerieKit = "bianca";
  showState("bianca");
  if (!v.fitted) {
    v.fitted = true;
    const x = v.root.position.x, z = v.root.position.z;
    fitValerieToTile();
    attachRifle(v.root);
    addMuzzle(v.root);
    v.root.position.x = x; v.root.position.z = z;
  }
  if (v.hook) log("Bianca clips: " + v.hook.clipNames.join(", "));
  writeSave({ kit: "intact" }); // don't persist Bianca as Valerie's kit
  setStatus("Bianca nude (18+) ready.");
  log("State → Bianca nude");
}

let mayaLoad = null; // in-flight / cached { root, hook } of the gated Maya test file
async function loadMaya() {
  if (!adultOn()) return openAdultGate();
  if (!MAYA_NUDE_URL) {
    setStatus("No Maya test route. Use ?maya=f4a, ?maya=f3y, ?maya=m12, ?maya=f4c, ?maya=f4d, ?maya=f4e, ?maya=f4f, ?maya=f4g, ?maya=f4h, ?maya=g1, ?maya=g2, ?maya=g3, ?maya=g4, ?maya=g5, or ?maya=g6.", true);
    return;
  }
  kitReq += 1;
  const req = kitReq;
  setStatus("Loading Maya (18+)…");
  if (!mayaLoad) {
    mayaLoad = (async () => {
      const r = await fetch("./adult/unlock", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirm18: adultOn() }) });
      if (!r.ok) throw new Error("18+ content is not available from this server (" + r.status + "). Start the game with start.py.");
      const { token } = await r.json();
      const l = new GLTFLoader();
      l.setRequestHeader({ "X-Adult-Token": token });
      const gltf = await l.loadAsync(MAYA_NUDE_URL);
      gltf.scene.traverse((n) => {
        if (n.isMesh) { n.castShadow = true; n.receiveShadow = true; n.frustumCulled = false; }
      });
      gltf.scene.userData.nudeFile = true;
      gltf.scene.userData.mayaFile = true;
      gltf.scene.userData.mayaRoute = _mayaQ;
      return { root: gltf.scene, hook: gltf.animations && gltf.animations.length ? attachMeshyCharacter(gltf, locInput) : null, fitted: false };
    })();
    mayaLoad.catch(() => { mayaLoad = null; });
  }
  let v;
  try {
    v = await mayaLoad;
  } catch (err) {
    log(String(err.message || err));
    if (req !== kitReq) return;
    return loadValerie("intact");
  }
  if (req !== kitReq) return;
  if (!adultOn()) return loadValerie("intact");
  swapValerie(v);
  valerieKit = "maya";
  showState("maya");
  if (!v.fitted) {
    v.fitted = true;
    const x = v.root.position.x, z = v.root.position.z;
    fitValerieToTile();
    attachRifle(v.root);
    addMuzzle(v.root);
    v.root.position.x = x; v.root.position.z = z;
  }
  if (v.hook) log("Maya clips: " + v.hook.clipNames.join(", "));
  writeSave({ kit: "intact" }); // don't persist Maya as Valerie's kit
  setStatus(_mayaQ ? "Maya nude (18+, test " + _mayaQ + ") ready." : "Maya nude (18+, live G6) ready.");
  log("State → Maya nude (" + (_mayaQ || "live") + ")");
}

let lunaLoad = null; // in-flight / cached { root, hook } of the Luna test file for this route
async function loadLuna() {
  if (!LUNA_ROUTE) {
    setStatus("No Luna test route. Use ?luna=intact, ?luna=damaged, ?luna=underwear or ?luna=nude.", true);
    return;
  }
  if (LUNA_ROUTE.adult && !adultOn()) return openAdultGate();
  kitReq += 1;
  const req = kitReq;
  setStatus("Loading Luna (" + _lunaQ + ", test)…");
  if (!lunaLoad) {
    lunaLoad = (async () => {
      const l = new GLTFLoader();
      if (LUNA_ROUTE.adult) {
        const r = await fetch("./adult/unlock", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ confirm18: adultOn() }) });
        if (!r.ok) throw new Error("18+ content is not available from this server (" + r.status + "). Start the game with start.py.");
        const { token } = await r.json();
        l.setRequestHeader({ "X-Adult-Token": token });
      }
      const gltf = await l.loadAsync(LUNA_ROUTE.url);
      gltf.scene.traverse((n) => {
        if (n.isMesh) { n.castShadow = true; n.receiveShadow = true; n.frustumCulled = false; }
      });
      if (LUNA_ROUTE.adult) gltf.scene.userData.nudeFile = true;
      gltf.scene.userData.lunaFile = true;
      gltf.scene.userData.lunaRoute = _lunaQ;
      gltf.scene.userData.fitH = LUNA_FIT_H;
      return { root: gltf.scene, hook: gltf.animations && gltf.animations.length ? attachMeshyCharacter(gltf, locInput) : null, fitted: false };
    })();
    lunaLoad.catch(() => { lunaLoad = null; });
  }
  let v;
  try {
    v = await lunaLoad;
  } catch (err) {
    log(String(err.message || err));
    if (req !== kitReq) return;
    return loadValerie("intact");
  }
  if (req !== kitReq) return;
  if (LUNA_ROUTE.adult && !adultOn()) return loadValerie("intact");
  swapValerie(v);
  valerieKit = "luna";
  showState("luna");
  if (!v.fitted) {
    v.fitted = true;
    const x = v.root.position.x, z = v.root.position.z;
    fitValerieToTile();
    attachRifle(v.root);
    addMuzzle(v.root);
    v.root.position.x = x; v.root.position.z = z;
  }
  if (v.hook) log("Luna clips: " + v.hook.clipNames.join(", "));
  writeSave({ kit: "intact" }); // don't persist Luna as Valerie's kit
  setStatus("Luna (" + _lunaQ + ", test) ready.");
  log("State → Luna " + _lunaQ + " (test)");
}

// Like Bianca's corr_idle_front (clip weights 1 on idle, 0 otherwise, mixer fade ~0.15s).
// Also enforced here so f4a_idle_corr stays gated if a clip has no morph track.
function gateMayaIdleCorr(dt) {
  if (!valerieRoot || !valerieRoot.userData.mayaFile) return;
  let target = 0;
  if (valerieHook && valerieHook.mixer) {
    for (const a of valerieHook.mixer._actions) {
      const n = (a.getClip().name || "").split("|").pop().trim().toLowerCase();
      if ((a.isRunning() || a.paused) && a.getEffectiveWeight() > 0.5 && n === "idle") target = 1;
    }
  }
  const k = 1 - Math.exp(-(Math.max(0, dt) || 0) * (1 / 0.15));
  if (valerieRoot.userData.mayaCorr == null) valerieRoot.userData.mayaCorr = target;
  valerieRoot.userData.mayaCorr += (target - valerieRoot.userData.mayaCorr) * Math.min(1, k);
  valerieRoot.traverse((n) => {
    if (!n.isMesh || !n.morphTargetDictionary) return;
    const i = n.morphTargetDictionary.f4a_idle_corr;
    if (i == null) return;
    n.morphTargetInfluences[i] = valerieRoot.userData.mayaCorr;
  });
}

const gateEl = document.getElementById("adult-gate");
const adultBtn = document.getElementById("btn-adult");
function refreshAdultUi() {
  const on = adultOn();
  document.querySelectorAll('[data-kit="nude"], #btn-deploy-nude, [data-char="bianca"]').forEach((b) => { b.hidden = !on; });
  document.querySelectorAll('[data-char="maya"]').forEach((b) => { b.hidden = !on; }); // live Maya available whenever 18+ is on
  document.querySelectorAll('[data-char="luna"]').forEach((b) => { b.hidden = !LUNA_ROUTE || (LUNA_ROUTE.adult && !on); }); // Luna only on ?luna= test routes
  adultBtn.textContent = "18+ content: " + (on ? "ON" : "OFF");
  adultBtn.classList.toggle("active", on);
}
function openAdultGate() { gateEl.hidden = false; }
document.getElementById("adult-yes").onclick = () => {
  gateEl.hidden = true;
  writeSave({ adultContent: true });
  refreshAdultUi();
  log("18+ content enabled.");
  if (_mayaQ && MAYA_NUDE_URLS[_mayaQ]) loadMaya().catch((err) => setStatus(String(err), true)); // auto-load only for explicit ?maya= test routes
  if (LUNA_ROUTE && LUNA_ROUTE.adult) loadLuna().catch((err) => setStatus(String(err), true)); // gated ?luna= test routes
};
document.getElementById("adult-no").onclick = () => { gateEl.hidden = true; };
adultBtn.onclick = () => {
  if (!adultOn()) return openAdultGate();
  writeSave({ adultContent: false, kit: valerieKit === "nude" ? "intact" : valerieKit });
  nudeLoad = null; // drop the cached nude file
  biancaLoad = null;
  mayaLoad = null;
  if (LUNA_ROUTE && LUNA_ROUTE.adult) lunaLoad = null;
  refreshAdultUi();
  log("18+ content disabled.");
  if (valerieKit === "nude" || valerieKit === "bianca" || valerieKit === "maya" || (valerieKit === "luna" && LUNA_ROUTE && LUNA_ROUTE.adult)) loadValerie("intact").catch((err) => setStatus(String(err), true));
};
refreshAdultUi();

function makeFallbackRifle() {
  const g = new THREE.Group();
  g.name = "held_rifle";
  const metal = new THREE.MeshStandardMaterial({ color: 0x23262b, metalness: 0.55, roughness: 0.4 });
  const stock = new THREE.MeshStandardMaterial({ color: 0x3a342c, roughness: 0.75 });
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.014, 0.42, 8), metal);
  barrel.rotation.x = Math.PI / 2;
  barrel.position.set(0, 0.04, 0.28);
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.07, 0.22), metal);
  body.position.set(0, 0.01, 0.02);
  const grip = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.09, 0.04), stock);
  grip.position.set(0, -0.04, -0.02);
  grip.name = "grip";
  const butt = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.08, 0.14), stock);
  butt.position.set(0, 0.01, -0.16);
  const muzzle = new THREE.Object3D();
  muzzle.name = "muzzle";
  muzzle.position.set(0, 0.04, 0.5);
  g.add(barrel, body, grip, butt, muzzle);
  g.userData.muzzle = muzzle;
  return g;
}

function findHand(root) {
  let hand = null;
  root.traverse((n) => {
    if (!n.isBone) return;
    if (!hand && /RightHand$/.test(n.name)) hand = n;
  });
  return hand;
}

function findRifle(root) {
  if (!root) return null;
  return root.getObjectByName("prop_story_rifle") || root.getObjectByName("prop_bianca_rifle") || root.userData.rifle || null;
}

function rifleOnHand(root) {
  const rifle = findRifle(root);
  const hand = root && findHand(root);
  if (!rifle || !hand) return false;
  for (let p = rifle.parent; p; p = p.parent) if (p === hand) return true;
  return false;
}

function seatRifle(root) {
  if (!root) return;
  if (!root.userData.rifle) attachRifle(root);
  const rifle = root.userData.rifle;
  if (!rifle) return;
  if (rifle.name === "prop_story_rifle" || rifle.name === "prop_bianca_rifle") {
    if (!root.userData.rifleSeatLogged) {
      root.userData.rifleSeatLogged = true;
      log(rifleOnHand(root) ? "Rifle grip seated on the right hand bone." : "Rifle prop found but not under a hand bone.");
    }
    return;
  }
  // Fallback prop: parent to the real hand bone if there is one; no vertex guessing.
  const hand = findHand(root);
  if (hand && rifle.parent !== hand) {
    hand.add(rifle);
    rifle.position.set(0, 0.08, 0.03);
    rifle.rotation.set(0, 0, 0);
  }
  if (!root.userData.rifleSeatLogged) {
    root.userData.rifleSeatLogged = true;
    log(hand ? "Fallback rifle parented to " + hand.name + "." : "No hand bone; fallback rifle left at the root.");
  }
}

function attachRifle(root) {
  if (!root) return;
  const baked = root.getObjectByName("prop_story_rifle") || root.getObjectByName("prop_bianca_rifle");
  if (baked) {
    root.userData.rifle = baked;
    seatRifle(root);
    return;
  }
  if (root.userData.rifle) {
    root.userData.rifle.removeFromParent();
    root.userData.rifle = null;
  }
  const src = rifleTemplate ? rifleTemplate.clone(true) : makeFallbackRifle();
  src.traverse((n) => {
    if (n.isMesh) {
      n.castShadow = true;
      n.frustumCulled = false;
    }
  });
  root.add(src);
  root.userData.rifle = src;
  seatRifle(root);
}

function muzzleWorld(root) {
  const rifle = root && root.userData.rifle;
  const muzzle = rifle && (rifle.userData.muzzle || rifle.getObjectByName("muzzle"));
  const out = new THREE.Vector3();
  if (muzzle) muzzle.getWorldPosition(out);
  else if (root) root.localToWorld(out.set(0.4, 1.25, 0.35));
  return out;
}

function spawnShot(from, to) {
  const flash = new THREE.PointLight(0xfff1b0, 12, 5);
  flash.position.copy(from);
  const burst = new THREE.Mesh(
    new THREE.SphereGeometry(0.07, 8, 8),
    new THREE.MeshBasicMaterial({ color: 0xffe7a0 })
  );
  burst.position.copy(from);
  const bullet = new THREE.Mesh(
    new THREE.SphereGeometry(0.025, 6, 6),
    new THREE.MeshBasicMaterial({ color: 0xfff6d2 })
  );
  bullet.position.copy(from);
  scene.add(flash, burst, bullet);
  const start = performance.now();
  function step(now) {
    const t = Math.min(1, (now - start) / 140);
    bullet.position.lerpVectors(from, to, t);
    flash.intensity = 12 * (1 - t);
    burst.scale.setScalar(1 + t * 2);
    if (t < 1) requestAnimationFrame(step);
    else {
      scene.remove(flash, burst, bullet);
      flash.dispose();
      burst.geometry.dispose();
      burst.material.dispose();
      bullet.geometry.dispose();
      bullet.material.dispose();
    }
  }
  requestAnimationFrame(step);
}

function maybeSwapDamaged() {
  const v = units.find((u) => u.id === "valerie");
  if (!v || damageSwapLock || v.hp <= 0) return;
  if (v.hp / v.maxHp > 0.4) return;
  if (valerieKit !== "intact") return;
  damageSwapLock = true;
  log("40% HP — outfit tears to damaged state.");
  showState("damaged");
  damageSwapLock = false;
}

function makeGruntMesh(unit) {
  const g = new THREE.Group();
  const body = new THREE.Mesh(
    new THREE.CapsuleGeometry(0.28, 1.05, 6, 12),
    new THREE.MeshStandardMaterial({ color: 0x5a3030, roughness: 0.7 })
  );
  body.position.y = 0.8;
  body.castShadow = true;
  const helm = new THREE.Mesh(
    new THREE.BoxGeometry(0.38, 0.22, 0.38),
    new THREE.MeshStandardMaterial({ color: 0x2a1818 })
  );
  helm.position.y = 1.42;
  g.add(body, helm);
  g.userData.unitId = unit.id;
  return g;
}

function syncEnemyMeshes() {
  for (const u of units) {
    if (u.side !== "enemy") continue;
    let m = enemyMeshes.get(u.id);
    if (!m) {
      m = makeGruntMesh(u);
      enemyMeshes.set(u.id, m);
      scene.add(m);
    }
    const w = worldOf(u.x, u.y);
    m.position.set(w.x, 0, w.z);
    m.visible = u.hp > 0;
  }
}

function addTree(parent, x, z, h) {
  const trunk = new THREE.Mesh(
    new THREE.CylinderGeometry(0.12, 0.16, h * 0.45, 6),
    new THREE.MeshStandardMaterial({ color: 0x4a3424, roughness: 0.9 })
  );
  trunk.position.set(x, h * 0.22, z);
  trunk.castShadow = true;
  const crown = new THREE.Mesh(
    new THREE.ConeGeometry(0.7, h * 0.62, 7),
    new THREE.MeshStandardMaterial({ color: 0x2d4630, roughness: 0.85 })
  );
  crown.position.set(x, h * 0.62, z);
  crown.castShadow = true;
  parent.add(trunk, crown);
}

function buildHubGround() {
  clearGroup(gridGroup);
  const g = new THREE.Group();
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(9, 48),
    new THREE.MeshStandardMaterial({ color: 0x3a4034, roughness: 0.92 })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  const tent = new THREE.Mesh(
    new THREE.ConeGeometry(1.4, 1.6, 4),
    new THREE.MeshStandardMaterial({ color: 0x6a6248, roughness: 0.8 })
  );
  tent.position.set(-2.2, 0.8, -1.4);
  tent.rotation.y = 0.4;
  tent.castShadow = true;
  const crate = new THREE.Mesh(
    new THREE.BoxGeometry(0.7, 0.55, 0.5),
    new THREE.MeshStandardMaterial({ color: 0x5a4a38, roughness: 0.7 })
  );
  crate.position.set(1.6, 0.28, 1.2);
  crate.castShadow = true;
  const logA = new THREE.Mesh(
    new THREE.CylinderGeometry(0.08, 0.08, 0.7, 6),
    new THREE.MeshStandardMaterial({ color: 0x3a2a1c })
  );
  logA.rotation.z = Math.PI / 2;
  logA.position.set(0.2, 0.08, 0.35);
  const fire = new THREE.PointLight(0xffaa66, 2.4, 8);
  // Oct 17: was (0, 0.45, 0) = inside Valerie's legs at the hub spot (orange glow on thighs/crotch/butt); sit it in front of her by the log
  fire.position.set(0.6, 0.4, 1.3);
  addTree(g, -4.5, -3.2, 4.2);
  addTree(g, 4.2, -2.4, 5.1);
  addTree(g, 3.6, 3.8, 3.8);
  addTree(g, -3.4, 4.1, 4.6);
  g.add(ground, tent, crate, logA, fire);
  gridGroup = g;
  scene.add(g);
}

function tileColor(kind, highlight) {
  if (highlight === "move") return 0x2e5a44;
  if (highlight === "atk") return 0x6a3030;
  if (highlight === "ambush") return 0x5a4a20;
  if (kind === TILE.COVER) return 0x4a4336;
  if (kind === TILE.BLOCK) return 0x1a1c20;
  return 0x2a332c;
}

function buildTacticsGrid(highlights = new Map()) {
  clearGroup(gridGroup);
  const g = new THREE.Group();
  const spanX = COLS * CELL;
  const spanZ = ROWS * CELL;
  const dirt = new THREE.Mesh(
    new THREE.BoxGeometry(spanX + 6, 0.4, spanZ + 6),
    new THREE.MeshStandardMaterial({ color: 0x2c3328, roughness: 0.95 })
  );
  dirt.position.y = -0.22;
  dirt.receiveShadow = true;
  g.add(dirt);
  const geo = new THREE.BoxGeometry(CELL * 0.96, 0.08, CELL * 0.96);
  for (let y = 0; y < ROWS; y++) {
    for (let x = 0; x < COLS; x++) {
      const kind = board[idx(x, y)];
      const mark = highlights.get(idx(x, y));
      const mesh = new THREE.Mesh(
        geo,
        new THREE.MeshStandardMaterial({ color: tileColor(kind, mark), roughness: 0.85 })
      );
      const w = worldOf(x, y);
      mesh.position.set(w.x, 0.04, w.z);
      mesh.receiveShadow = true;
      mesh.userData.tile = { x, y };
      g.add(mesh);
      if (kind === TILE.COVER) {
        const crate = new THREE.Mesh(
          new THREE.BoxGeometry(0.7, 1.1, 0.45),
          new THREE.MeshStandardMaterial({ color: 0x5a4a38, roughness: 0.7 })
        );
        crate.position.set(w.x, 0.55, w.z);
        crate.castShadow = true;
        crate.userData.cover = true;
        g.add(crate);
      }
      if (kind === TILE.BLOCK) {
        addTree(g, w.x, w.z, 4.4);
      }
    }
  }
  gridGroup = g;
  scene.add(g);
}

// Directional-cover preview (Oct 18): shield on move tiles (full = covered vs every grunt,
// half = vs some, open = crate next to it but every grunt flanks), hit-chance tags over grunts in range.
const iconTex = new Map();
function canvasTex(key, draw, w = 128, h = 128) {
  if (iconTex.has(key)) return iconTex.get(key);
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  iconTex.set(key, t);
  return t;
}
function shieldPath(ctx, w, h) {
  ctx.beginPath();
  ctx.moveTo(w * 0.5, h * 0.08);
  ctx.lineTo(w * 0.86, h * 0.2);
  ctx.quadraticCurveTo(w * 0.86, h * 0.68, w * 0.5, h * 0.92);
  ctx.quadraticCurveTo(w * 0.14, h * 0.68, w * 0.14, h * 0.2);
  ctx.closePath();
}
function shieldTex(kind) {
  return canvasTex("shield_" + kind, (ctx, w, h) => {
    ctx.lineWidth = 9;
    shieldPath(ctx, w, h);
    ctx.fillStyle = "rgba(10,14,20,0.75)";
    ctx.fill();
    if (kind === "full" || kind === "half") {
      ctx.save();
      shieldPath(ctx, w, h);
      ctx.clip();
      ctx.fillStyle = "#7dd8ff";
      ctx.fillRect(0, 0, kind === "full" ? w : w / 2, h);
      ctx.restore();
    }
    shieldPath(ctx, w, h);
    ctx.strokeStyle = kind === "open" ? "#d36b6b" : "#e8f6ff";
    ctx.stroke();
    if (kind === "open") { // struck through: crate faces away from every grunt
      ctx.beginPath(); ctx.moveTo(w * 0.2, h * 0.85); ctx.lineTo(w * 0.8, h * 0.15); ctx.stroke();
    }
  });
}
function tagTex(text, covered) {
  return canvasTex("tag_" + text + covered, (ctx, w, h) => {
    ctx.fillStyle = "rgba(10,14,20,0.82)";
    ctx.beginPath(); ctx.roundRect(4, 4, w - 8, h - 8, 18); ctx.fill();
    ctx.strokeStyle = covered ? "#7dd8ff" : "#c9a46a"; ctx.lineWidth = 5; ctx.stroke();
    ctx.fillStyle = covered ? "#7dd8ff" : "#f2d9a8";
    ctx.font = "bold 46px sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(text, w / 2, h / 2 + 2);
  }, 256, 96);
}
function addSprite(g, tex, x, y, z, sx, sy, data) {
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
  sp.position.set(x, y, z);
  sp.scale.set(sx, sy, 1);
  sp.renderOrder = 5;
  sp.raycast = () => {};
  sp.userData.coverIcon = data;
  g.add(sp);
  return sp;
}
function tileCoverKind(tile, enemies) {
  let n = 0, adj = false;
  for (const e of enemies) {
    const c = coverAgainst(board, tile, e);
    adj = adj || c.adjacent;
    if (c.covered) n += 1;
  }
  if (!adj || !enemies.length) return null;
  return n === enemies.length ? "full" : n > 0 ? "half" : "open";
}
function coverNote(attacker, target) {
  const c = coverAgainst(board, target, attacker);
  if (c.covered) return { tag: "in cover", line: `Cover blocks — ${target.name} behind crate ${c.crate.x},${c.crate.y} (−25%)` };
  if (c.adjacent) return { tag: "flanked", line: `Flanked - no cover for ${target.name}` };
  return null;
}
let coverIcons = [];
function paintCoverIcons(moveTiles, v) {
  coverIcons = [];
  if (!gridGroup || !v) return;
  const enemies = living(units, "enemy");
  if (!moveTiles.includes(idx(v.x, v.y))) moveTiles = moveTiles.concat([idx(v.x, v.y)]); // her current tile too
  for (const i of moveTiles) {
    const t = { x: i % COLS, y: Math.floor(i / COLS) };
    const kind = tileCoverKind(t, enemies);
    if (!kind) continue;
    const w = worldOf(t.x, t.y);
    addSprite(gridGroup, shieldTex(kind), w.x + CELL * 0.27, 0.32, w.z - CELL * 0.27, 0.36, 0.36, { tile: t, kind });
    coverIcons.push({ x: t.x, y: t.y, kind });
  }
  if (phase === "player" && !valerieActed) {
    for (const e of enemies) {
      if (manhattan(v, e) > v.atkRange) continue;
      const pct = hitChance({ attacker: v, target: e, board, rangeTiles: manhattan(v, e) });
      const covered = coverAgainst(board, e, v).covered;
      const w = worldOf(e.x, e.y);
      addSprite(gridGroup, tagTex(pct + "%" + (covered ? " cover" : ""), covered), w.x, 2.05, w.z, covered ? 1.05 : 0.7, 0.36, { enemy: e.id, pct, covered });
      if (covered) addSprite(gridGroup, shieldTex("full"), w.x - (covered ? 0.62 : 0.45), 2.05, w.z, 0.3, 0.3, { enemy: e.id });
    }
  }
}

function paintRanges() {
  const highlights = new Map();
  const moveTiles = [];
  const v = units.find((u) => u.id === "valerie");
  if (v && v.hp > 0 && phase === "player" && !valerieMoved) {
    const flood = moveFlood(board, units, v, v.move, true);
    for (const i of flood.keys()) { highlights.set(i, "move"); moveTiles.push(i); }
  }
  if (v && v.hp > 0 && phase === "player" && !valerieActed) {
    for (const e of living(units, "enemy")) {
      if (manhattan(v, e) <= v.atkRange) highlights.set(idx(e.x, e.y), "atk");
    }
  }
  if (ambushTile) highlights.set(idx(ambushTile.x, ambushTile.y), "ambush");
  buildTacticsGrid(highlights);
  if (mode === "tactics") paintCoverIcons(moveTiles, v && v.hp > 0 ? v : null);
}

function setMode(next) {
  mode = next;
  epoch += 1;
  pendingAmbush = false;
  modeLabel.textContent = next === "hub" ? "Camp hub" : "Forest Ridge";
  document.getElementById("hub-actions").hidden = next !== "hub";
  document.getElementById("tactics-actions").hidden = next !== "tactics";
  const hintEl = document.getElementById("hint");
  if (hintEl) hintEl.textContent = next === "hub"
    ? "Talk to raise loyalty · pick an outfit · Deploy to Forest Ridge · drag orbit"
    : "Green tile: move · red grunt: fire · shield: cover (half = flanked by some) · drag: orbit";
  if (next === "hub") {
    controls.maxDistance = 22;
    scene.fog = new THREE.Fog(0x1a1520, 18, 40);
    scene.background = new THREE.Color(0x1a1520);
    camera.position.set(2.4, 1.8, 4.2);
    controls.target.set(0, 0.9, 0);
    buildHubGround();
    if (valerieRoot) valerieRoot.position.set(0, valerieRoot.position.y, 0);
    for (const m of enemyMeshes.values()) m.visible = false;
    controls.update();
    turnEl.textContent = "Evening — camp";
    battleOver = null;
    hideOverlay();
    phase = "player";
    busy = false;
    units = defaultUnits();   // back at camp Valerie recovers to full HP
    updateHp();
    clearLog();
    log("Camp: Talk with Valerie to raise loyalty, pick an outfit, then Deploy to Forest Ridge.");
    updateTalkButton();
  } else {
    battleOver = null;
    hideOverlay();
    clearLog();
    units = defaultUnits();
    busy = false;
    damageSwapLock = false;
    valerieMoved = false;
    valerieActed = false;
    phase = "player";
    ambushTile = null;
    selected = units.find((u) => u.id === "valerie");
    paintRanges();
    syncEnemyMeshes();
    const spawn = selected;
    const focus = spawn ? worldOf(spawn.x, spawn.y) : { x: 0, z: 0 };
    scene.fog = new THREE.Fog(0x151820, 28, 70);
    scene.background = new THREE.Color(0x1c2430);
    // Frame the whole ridge so grunts are on screen (they spawned off-camera before).
    void focus;
    controls.target.set(0, 0, 0.6);
    camera.position.set(0, 10.5, 10.5);
    controls.update();
    frameTactics();
    requestAnimationFrame(frameTactics);
    fitValerieToTile();
    placeValerieOnTile(spawn.x, spawn.y, 1, 0);
    requestAnimationFrame(() => { if (mode === "tactics") paintRanges(); });
    updateHp();
    turnEl.textContent = "Player turn — " + (valerieKit === "nude" ? "nude" : "clothed");
    log("Forest Ridge as " + (valerieKit === "nude" ? "nude" : "clothed") + ". Click a green tile to move, a grunt to fire.");
  }
}

function updateHp() {
  const v = units.find((u) => u.id === "valerie");
  if (!v) return;
  const pct = Math.max(0, v.hp / v.maxHp);
  hpFill.style.width = (pct * 100).toFixed(0) + "%";
  hpBar.classList.toggle("low", pct < 0.35);
  hpLabel.textContent = `${v.name}  ${v.hp}/${v.maxHp}`;
}

function showPct(n, tag) {
  pctEl.textContent = n + "%" + (tag ? " · " + tag : "");
  pctEl.style.display = "block";
  setTimeout(() => { pctEl.style.display = "none"; }, 700);
}

function roll(pct) {
  return Math.random() * 100 < pct;
}

function applyDamage(target, dmg, label) {
  target.hp = Math.max(0, target.hp - dmg);
  log(`${label} hits ${target.name} for ${dmg}. (${target.hp}/${target.maxHp})`);
  if (target.hp <= 0) log(target.name + " is down.");
  if (target.id === "valerie" && target.hp > 0) locInput.hurt = true;
  updateHp();
  syncEnemyMeshes();
  if (target.id === "valerie") maybeSwapDamaged();
  if (target.hp <= 0) checkEnd();
}

function checkEnd() {
  if (battleOver) return battleOver;
  if (!living(units, "enemy").length) {
    log("Ridge clear. Extract unlocked.");
    turnEl.textContent = "Victory — return to camp";
    save.loyalty = writeSave({ loyalty: Math.min(LOYALTY_MAX, (Number(loadSave().loyalty) || 0) + 1) }).loyalty;
    loyaltyEl.textContent = String(save.loyalty);
    endBattle("win");
    return "win";
  }
  const v = units.find((u) => u.id === "valerie");
  if (!v || v.hp <= 0) {
    log("Valerie is down. Retreat to camp.");
    turnEl.textContent = "Defeat";
    endBattle("lose");
    return "lose";
  }
  return null;
}

function lerpMove(obj, from, to, seconds, onDone) {
  const start = performance.now();
  const a = worldOf(from.x, from.y);
  const b = worldOf(to.x, to.y);
  // Only Valerie drives her animation input; grunts moving must not make her walk in place.
  const isValerie = obj === valerieRoot;
  const myEpoch = epoch;
  if (isValerie) {
    locInput.x = Math.sign(b.x - a.x);
    locInput.z = Math.sign(b.z - a.z);
    locInput.run = manhattan(from, to) >= 3;
    lastMove = { dist: manhattan(from, to), run: locInput.run, clips: [], handOk: true };
  }
  function step(now) {
    if (myEpoch !== epoch) {
      if (isValerie) { locInput.x = 0; locInput.z = 0; locInput.run = false; }
      return;
    }
    const t = Math.min(1, (now - start) / (seconds * 1000));
    const x = a.x + (b.x - a.x) * t;
    const z = a.z + (b.z - a.z) * t;
    obj.position.x = x;
    obj.position.z = z;
    obj.rotation.y = Math.atan2(b.x - a.x, b.z - a.z);
    if (t < 1) requestAnimationFrame(step);
    else {
      if (isValerie) {
        locInput.x = 0;
        locInput.z = 0;
        locInput.run = false;
      }
      onDone();
    }
  }
  requestAnimationFrame(step);
}

// #1: lock input the moment the player fires (one shot per turn); unlocked when the shot resolves.
function playerFire(v, enemy) {
  valerieActed = true;
  busy = true;
  fireAt(v, enemy, true);
}

function fireAt(attacker, target, playerShot = false) {
  const rangeTiles = manhattan(attacker, target);
  const pct = hitChance({ attacker, target, board, rangeTiles });
  const note = coverNote(attacker, target);
  showPct(pct, note && note.tag);
  log(`${attacker.name} fires at ${target.name} — ${pct}%`);
  if (note) log(note.line);
  const dx = target.x - attacker.x;
  const dy = target.y - attacker.y;
  if (attacker.id === "valerie" && valerieRoot) {
    locInput.attack = true;
    valerieRoot.rotation.y = Math.atan2(dx, dy);
    const w = worldOf(target.x, target.y);
    const to = new THREE.Vector3(w.x, 1.05, w.z);
    // Spawn once the fire clip has taken over the pose (crossfade is 0.08 s), so the flash sits on the muzzle.
    later(() => {
      valerieRoot.updateMatrixWorld(true);
      const from = muzzleWorld(valerieRoot);
      const clips = valerieHook ? valerieHook.mixer._actions.filter((a) => a.isRunning() && a.getEffectiveWeight() > 0.5).map((a) => a.getClip().name) : [];
      lastShot = { from: from.toArray(), t: performance.now(), clips };
      spawnShot(from, to);
    }, 110);
  }
  later(() => {
    const didHit = roll(pct);
    if (didHit) applyDamage(target, attacker.dmg, attacker.name);
    else log("Miss.");
    if (attacker.id === "valerie" && lastShot) lastShot.result = { hit: didHit, target: target.id, hp: target.hp };
    locInput.attack = false;
    if (playerShot) busy = false;
    const end = checkEnd();
    if (!end && attacker.side === "player" && phase === "player") {
      valerieActed = true;
      maybeEndPlayer();
    }
  }, 380);
}

function maybeEndPlayer() {
  if (battleOver) return;
  if (valerieMoved && valerieActed) startEnemyTurn();
  else {
    turnEl.textContent = valerieMoved ? "Act (Attack / Cover Ambush / Wait)" : "Move or Act";
    paintRanges();
  }
}

function startEnemyTurn() {
  if (battleOver) return;
  phase = "enemy";
  turnEl.textContent = "Enemy turn";
  paintRanges(); // clear move tiles / hit tags; only Valerie's own cover shield stays up
  const queue = living(units, "enemy");
  busy = true;
  function next(i) {
    if (battleOver) { busy = false; return; }
    if (i >= queue.length) {
      phase = "player";
      valerieMoved = false;
      valerieActed = false;
      busy = false;
      turnEl.textContent = "Player turn — Move then Act";
      paintRanges();
      return;
    }
    const e = queue[i];
    if (e.hp <= 0) { next(i + 1); return; } // killed by an ambush earlier this turn
    actEnemy(e, () => next(i + 1));
  }
  next(0);
}

// #2: Cover Ambush trips when a grunt's move ends on, or runs through, the painted tile
// (the tile lies on a shortest route from its start to its destination). The grunt is stopped there.
function ambushOnRoute(e, from, dest) {
  if (!ambushTile) return false;
  if (dest.x === ambushTile.x && dest.y === ambushTile.y) return true;
  const flood = moveFlood(board, units.filter((u) => u !== e), { x: from.x, y: from.y }, e.move);
  const dA = flood.get(idx(ambushTile.x, ambushTile.y));
  const dD = flood.get(idx(dest.x, dest.y));
  return dA != null && dD != null && dA > 0 && dA + manhattan(ambushTile, dest) === dD;
}

function actEnemy(e, done) {
  const plan = enemyTurnPlan(board, units, e);
  const mesh = enemyMeshes.get(e.id);
  if (plan.type === "move" && mesh) {
    const from = { x: e.x, y: e.y };
    const trip = ambushOnRoute(e, from, plan.tile);
    const dest = trip ? { x: ambushTile.x, y: ambushTile.y } : plan.tile;
    e.x = dest.x;
    e.y = dest.y;
    const dist = manhattan(from, dest);
    lerpMove(mesh, from, dest, 0.18 * Math.max(1, dist), () => {
      if (trip) {
        const v = units.find((u) => u.id === "valerie");
        ambushTile = null;
        log("Cover Ambush trips on " + e.name + " at " + dest.x + "," + dest.y);
        paintRanges();
        fireAt(v, e);
        later(() => {
          if (battleOver) return;
          if (e.hp > 0 && manhattan(e, v) <= e.atkRange) {
            fireAt(e, v);
            later(done, 500);
          } else done();
        }, 500);
        return;
      }
      if (plan.thenAttack) fireAt(e, plan.target);
      later(done, plan.thenAttack ? 500 : 80);
    });
    return;
  }
  if (plan.type === "attack") {
    fireAt(e, plan.target);
    later(done, 500);
    return;
  }
  done();
}

function onPointer(ev) {
  if (mode !== "tactics" || busy || phase !== "player" || battleOver) return;
  if (ev.target.closest && ev.target.closest("#hud, #log, #top, button")) return;
  pointer.x = (ev.clientX / innerWidth) * 2 - 1;
  pointer.y = -(ev.clientY / innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  if (!pendingAmbush) {
    const live = [...enemyMeshes.values()].filter((m) => m.visible);
    const eh = raycaster.intersectObjects(live, true)[0];
    if (eh) {
      let o = eh.object;
      while (o && !o.userData.unitId) o = o.parent;
      const enemy = o && units.find((u) => u.id === o.userData.unitId && u.hp > 0);
      const vv = units.find((u) => u.id === "valerie");
      if (enemy && vv && vv.hp > 0) {
        if (valerieActed) log("Valerie already acted this turn.");
        else if (manhattan(vv, enemy) > vv.atkRange) log(enemy.name + " is out of range (" + manhattan(vv, enemy) + " > " + vv.atkRange + ").");
        else playerFire(vv, enemy);
        return;
      }
    }
  }
  const hits = raycaster.intersectObjects(gridGroup ? gridGroup.children : [], false);
  const hit = hits.find((h) => h.object.userData.tile);
  if (!hit) return;
  const tile = hit.object.userData.tile;
  const v = units.find((u) => u.id === "valerie");
  if (!v || v.hp <= 0) return;

  if (pendingAmbush) {
    const occupied = units.some((u) => u.hp > 0 && u.x === tile.x && u.y === tile.y);
    if (occupied || board[idx(tile.x, tile.y)] !== TILE.OPEN) {
      log("Cover Ambush needs an empty open tile.");
      return;
    }
    ambushTile = { x: tile.x, y: tile.y };
    pendingAmbush = false;
    valerieActed = true;
    log("Cover Ambush set on " + tile.x + "," + tile.y);
    maybeEndPlayer();
    return;
  }

  const enemy = living(units, "enemy").find((e) => e.x === tile.x && e.y === tile.y);
  if (enemy && !valerieActed && manhattan(v, enemy) <= v.atkRange) {
    playerFire(v, enemy);
    return;
  }

  if (!valerieMoved) {
    const flood = moveFlood(board, units, v, v.move, true);
    if (flood.has(idx(tile.x, tile.y)) && !(tile.x === v.x && tile.y === v.y)) {
      const from = { x: v.x, y: v.y };
      v.x = tile.x;
      v.y = tile.y;
      valerieMoved = true;
      busy = true;
      const dist = manhattan(from, tile);
      lerpMove(valerieRoot, from, tile, 0.16 * dist, () => {
        busy = false;
        const en = living(units, "enemy");
        const kind = tileCoverKind(v, en);
        const nCov = en.filter((e) => coverAgainst(board, v, e).covered).length;
        log("Valerie to " + tile.x + "," + tile.y + (kind === "full" ? " (in cover)" : kind === "half" ? ` (half cover: ${nCov}/${en.length} grunts)` : kind === "open" ? " (crate faces away — flanked)" : ""));
        // face the crate that covers her against the nearest grunt (else the nearest grunt)
        const near = en.slice().sort((a, b) => manhattan(v, a) - manhattan(v, b))[0];
        if (near && valerieRoot) {
          const c = coverAgainst(board, v, near);
          const f = c.covered ? c.crate : near;
          valerieRoot.rotation.y = Math.atan2(f.x - v.x, f.y - v.y);
        }
        maybeEndPlayer();
      });
    } else if (!(tile.x === v.x && tile.y === v.y)) {
      log("Can't move there.");
    }
  } else if (!enemy) {
    log("Can't move there.");
  }
}

let pendingAmbush = false;

async function deploy(kitKey) {
  if (busy || mode !== "hub") return;
  if (kitKey === "nude" && !adultOn()) return openAdultGate();
  writeSave({ talkUsed: false }); // a new day starts with the next camp visit
  busy = true;
  try {
    await loadValerie(kitKey);
    setMode("tactics");
  } catch (err) {
    setStatus(String(err), true);
  } finally {
    busy = false;
  }
}

// Deploy clothed keeps the outfit picked in camp unless it is nude.
document.getElementById("btn-deploy").onclick = () => deploy(["intact", "damaged", "underwear"].includes(valerieKit) ? valerieKit : "intact");
document.getElementById("btn-deploy-nude").onclick = () => deploy("nude");
document.getElementById("btn-camp").onclick = () => setMode("hub");
function updateTalkButton() {
  const b = document.getElementById("btn-talk");
  const s = loadSave();
  const capped = (Number(s.loyalty) || 0) >= LOYALTY_MAX;
  b.disabled = Boolean(s.talkUsed) || capped;
  b.title = capped ? "Loyalty is at max (" + LOYALTY_MAX + ")" : s.talkUsed ? "Already talked this evening; deploy first" : "";
}
document.getElementById("btn-talk").onclick = () => {
  if (mode !== "hub") return;
  const cur = loadSave();
  const lv = Number(cur.loyalty) || 0;
  if (lv >= LOYALTY_MAX) { log("Loyalty is already at max (" + LOYALTY_MAX + ")."); updateTalkButton(); return; }
  if (cur.talkUsed) { log("You already talked with Valerie this evening."); updateTalkButton(); return; }
  const s = writeSave({ loyalty: Math.min(LOYALTY_MAX, lv + 1), talks: (cur.talks || 0) + 1, talkUsed: true });
  save.loyalty = s.loyalty;
  loyaltyEl.textContent = String(s.loyalty);
  log("Talk with Valerie. Loyalty " + s.loyalty + "/" + LOYALTY_MAX + ". Cover partner flag " + (s.loyalty >= 2 ? "ON" : "locked at 2"));
  updateTalkButton();
};
document.getElementById("btn-wait").onclick = () => {
  if (mode !== "tactics" || phase !== "player" || busy || battleOver) return;
  if (valerieMoved && valerieActed) return;
  pendingAmbush = false;
  valerieActed = true;
  valerieMoved = true;
  log("Hold position.");
  maybeEndPlayer();
};
document.getElementById("btn-ambush").onclick = () => {
  if (mode !== "tactics" || phase !== "player" || busy || valerieActed || battleOver) return;
  pendingAmbush = true;
  log("Cover Ambush: click a tile the grunt will step on.");
};
document.getElementById("btn-reset").onclick = () => {
  if (mode === "tactics") setMode("tactics");
};

document.querySelectorAll("[data-kit]").forEach((b) => {
  b.onclick = () => {
    loadValerie(b.dataset.kit).then(() => {
      if (mode === "tactics") {
        const v = units.find((u) => u.id === "valerie");
        if (v) placeValerieOnTile(v.x, v.y, 1, 0);
      }
    }).catch((err) => setStatus(String(err), true));
  };
});
document.querySelectorAll("[data-char=\"bianca\"]").forEach((b) => {
  b.onclick = () => {
    loadBianca().catch((err) => setStatus(String(err), true));
  };
});
document.querySelectorAll("[data-char=\"maya\"]").forEach((b) => {
  b.onclick = () => {
    loadMaya().catch((err) => setStatus(String(err), true));
  };
});
document.querySelectorAll("[data-char=\"luna\"]").forEach((b) => {
  b.onclick = () => {
    loadLuna().catch((err) => setStatus(String(err), true));
  };
});


let tapStart = null;
addEventListener("pointerdown", (ev) => {
  tapStart = { x: ev.clientX, y: ev.clientY, target: ev.target };
});
addEventListener("pointerup", (ev) => {
  if (!tapStart) return;
  const moved = Math.hypot(ev.clientX - tapStart.x, ev.clientY - tapStart.y);
  const start = tapStart;
  tapStart = null;
  if (moved > 14) return;
  onPointer(ev);
});
addEventListener("pointercancel", () => { tapStart = null; });
addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  frameTactics();
});
document.getElementById("overlay-camp").onclick = () => setMode("hub");

addEventListener("keydown", (e) => {
  if (e.repeat) return;
  if (mode === "tactics" && e.code === "KeyR") document.getElementById("btn-reset").click();
  if (mode === "tactics" && e.code === "KeyC") document.getElementById("btn-camp").click();
  if (mode === "hub" && !busy && e.code === "KeyG") document.getElementById("btn-deploy").click();
  if (mode === "hub" && !busy && e.code === "KeyN") { if (adultOn()) document.getElementById("btn-deploy-nude").click(); else openAdultGate(); }
});

// Oct 18 stage 2: small soft spring on the optional jiggle_* bones (breast/glute). No-op if the GLB has no such bones.
const JIGGLE = { names: ["jiggle_breast_L", "jiggle_breast_R", "jiggle_glute_L", "jiggle_glute_R"], k: 140, c: 11, max: 0.012, list: null, root: null, off: false };
const _jA = new THREE.Vector3(), _jB = new THREE.Vector3(), _jC = new THREE.Vector3();
function jiggleStep(dt) {
  if (JIGGLE.off || !valerieRoot || !(dt > 0)) return;
  try {
    if (JIGGLE.root !== valerieRoot) {
      JIGGLE.root = valerieRoot; JIGGLE.list = [];
      valerieRoot.traverse((n) => {
        if (n.isBone && JIGGLE.names.includes(n.name) && n.parent) JIGGLE.list.push({ b: n, rest: n.position.clone(), p: null, v: new THREE.Vector3() });
      });
    }
    for (const j of JIGGLE.list) {
      j.b.position.copy(j.rest);
      j.b.parent.updateWorldMatrix(true, false);
      const anchor = j.b.parent.localToWorld(_jA.copy(j.rest));
      const s = valerieRoot.getWorldScale(_jC).x || 1;
      if (!j.p) { j.p = anchor.clone(); continue; }
      if (j.p.distanceTo(anchor) > 0.5 * s) { j.p.copy(anchor); j.v.set(0, 0, 0); continue; } // teleport/state change
      const steps = Math.max(1, Math.ceil(dt / 0.008)), h = dt / steps;
      for (let i = 0; i < steps; i++) {
        _jB.copy(anchor).sub(j.p).multiplyScalar(JIGGLE.k).addScaledVector(j.v, -JIGGLE.c);
        j.v.addScaledVector(_jB, h); j.p.addScaledVector(j.v, h);
      }
      _jB.copy(j.p).sub(anchor);
      const lim = JIGGLE.max * s;
      if (_jB.length() > lim) { _jB.setLength(lim); j.p.copy(anchor).add(_jB); }
      const local = j.b.parent.worldToLocal(_jB.add(anchor));
      j.b.position.copy(local);
    }
  } catch (e) {
    JIGGLE.off = true; console.warn("jiggle disabled", e);
  }
}

function tick() {
  const delta = Math.min(clock.getDelta(), 0.05);
  locInput.aim = mode === "tactics" && phase === "player" && valerieMoved && !valerieActed;
  const showMarker = mode === "tactics" && valerieRoot;
  valerieRing.visible = valerieRim.visible = Boolean(showMarker);
  if (showMarker) {
    valerieRing.position.set(valerieRoot.position.x, 0.1, valerieRoot.position.z);
    valerieRim.position.set(valerieRoot.position.x - 0.6, 1.8, valerieRoot.position.z - 0.9);
  }
  const campLit = mode === "hub" && Boolean(valerieRoot);
  campKey.visible = campRim.visible = campLit;
  if (campLit) {
    const p = valerieRoot.position;
    campKey.position.set(p.x + 1.2, 1.75, p.z + 2.4);
    campKey.target.position.set(p.x, 1.35, p.z);
    campRim.position.set(p.x - 0.9, 1.9, p.z - 1.1);
  }
  if (valerieHook) valerieHook.update(delta, locInput);
  gateMayaIdleCorr(delta);
  jiggleStep(delta);
  if (lastMove && valerieHook && (locInput.x || locInput.z)) {
    for (const a of valerieHook.mixer._actions) {
      const n = a.getClip().name;
      if (a.isRunning() && a.getEffectiveWeight() > 0.5 && !lastMove.clips.includes(n)) lastMove.clips.push(n);
    }
    if (valerieRoot && !rifleOnHand(valerieRoot)) lastMove.handOk = false;
  }
  locInput.attack = false;
  locInput.hurt = false;
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}

const bootKit = save.kit === "bible" ? "damaged" : (save.kit === "nude" && !adultOn()) ? "intact" : (KITS[save.kit] ? save.kit : "intact");
loadValerie(bootKit)
  .then(() => {
    if (mode === "hub") setMode("hub");
    if (_mayaQ && MAYA_NUDE_URLS[_mayaQ] && adultOn()) loadMaya().catch((err) => setStatus(String(err), true)); // auto-load only for explicit ?maya= test routes
    if (LUNA_ROUTE && (!LUNA_ROUTE.adult || adultOn())) loadLuna().catch((err) => setStatus(String(err), true)); // ?luna= test routes
    const rifle = valerieRoot && valerieRoot.getObjectByName("prop_story_rifle");
    if (rifle && rifleOnHand(valerieRoot)) {
      valerieRoot.userData.rifle = rifle;
      if (!rifle.getObjectByName("muzzle")) {
        const muzzle = new THREE.Object3D();
        muzzle.name = "muzzle";
        muzzle.position.set(0.45, 0, 0);
        rifle.add(muzzle);
      }
      log("Camp online. One skeleton, states hide and show. Rifle is on RightHand.");
    } else {
      log("Camp online. Rifle is not on a RightHand bone in this file.");
    }
  })
  .catch((err) => {
    setStatus("Serve this folder over http. " + err, true);
  });
tick();

// Read-only debug handle for automated checks.
window.__cc = {
  mode: () => mode,
  phase: () => phase,
  units: () => units,
  moveTiles: () => (gridGroup ? gridGroup.children.filter((m) => m.userData.tile && m.material && m.material.color.getHex() === tileColor(0, "move")).length : 0),
  camera: () => camera,
  enemyMeshes: () => [...enemyMeshes.values()],
  valerie: () => valerieRoot,
  hook: () => valerieHook,
  lastShot: () => lastShot,
  lastMove: () => lastMove,
  muzzle: () => (valerieRoot ? muzzleWorld(valerieRoot).toArray() : null),
  locInput: () => ({ ...locInput }),
  battleOver: () => battleOver,
  logRows: () => [...logEl.children].map((d) => d.textContent),
  freeRect: () => freeRect(),
  epoch: () => epoch,
  coverIcons: () => coverIcons.slice(),
  cover: (tx, ty, sx, sy) => coverAgainst(board, { x: tx, y: ty }, { x: sx, y: sy }),
  hitPreview: (aId, tId) => { const a = units.find((u) => u.id === aId), t = units.find((u) => u.id === tId); return a && t ? { pct: hitChance({ attacker: a, target: t, board, rangeTiles: manhattan(a, t) }), ...coverAgainst(board, t, a) } : null; },
  // test-only: only active with ?debug=1
  debugSetHp: (id, hp) => { if (!/debug=1/.test(location.search)) return false; const u = units.find((x) => x.id === id); if (!u) return false; u.hp = hp; updateHp(); syncEnemyMeshes(); return true; },
  flags: () => ({ moved: valerieMoved, acted: valerieActed, busy }),
};
