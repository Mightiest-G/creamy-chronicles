import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { attachMeshyCharacter } from "./meshy_mixer.js";
import {
  CELL, COLS, ROWS, TILE,
  makeBoard, idx, inBounds, worldOf, manhattan,
  moveFlood, behindCover, hitChance, defaultUnits, living, enemyTurnPlan,
} from "./tactics.js";

const TRIPO_RIFLE_URL = "./assets/char/prop_tripo_rifle.glb";
let tripoRifleTemplate = null;
const KITS = {
  intact: { state: "state_intact", label: "Intact" },
  damaged: { state: "state_damaged", label: "Damaged" },
  bible: { state: "state_damaged", label: "Damaged" },
  underwear: { state: "state_underwear", label: "Underwear" },
  nude: { state: "state_nude", label: "Nude" },
};

const SAVE_KEY = "creamy_chronicles_slice_v1";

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
  const row = document.createElement("div");
  row.textContent = msg;
  logEl.prepend(row);
  while (logEl.children.length > 24) logEl.lastChild.remove();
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

scene.add(new THREE.HemisphereLight(0xdde6ff, 0x3a3428, 1.4));
const sun = new THREE.DirectionalLight(0xfff2dd, 1.6);
sun.position.set(6, 10, 5);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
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

const locInput = { x: 0, z: 0, run: false, attack: false, hurt: false };
let rifleTemplate = null;
let damageSwapLock = false;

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
    || valerieRoot;
  const rifle = valerieRoot.getObjectByName("prop_story_rifle");
  if (rifle) rifle.visible = false;
  body.updateWorldMatrix(true, true);
  const box = new THREE.Box3().setFromObject(body);
  const size = new THREE.Vector3();
  box.getSize(size);
  const height = size.y || 1;
  const footprint = Math.max(size.x, size.z) || 1;
  const targetH = 1.7;
  const targetFoot = CELL * 0.55;
  const factor = Math.min(targetH / height, targetFoot / footprint);
  if (factor > 0 && Number.isFinite(factor) && Math.abs(factor - 1) > 0.04) {
    valerieRoot.scale.multiplyScalar(factor);
  }
  if (rifle) rifle.visible = false;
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
  const kit = KITS[kitKey] || KITS.intact;
  if (!valerieRoot) return;
  const wanted = kit.state;
  let shown = 0;
  valerieRoot.traverse((n) => {
    if (!n.isMesh) return;
    if (n.name === "prop_story_rifle" || n.name.startsWith("Cylinder")) {
      n.visible = false;
      return;
    }
    if (n.name === "held_rifle" || n.name === "held_rifle_mesh" || (n.parent && (n.parent.name === "held_rifle" || n.parent.name === "held_rifle_mesh"))) return;
    const isState = n.name && n.name.startsWith("state_");
    const on = isState && n.name === wanted;
    n.visible = on;
    if (on) shown += 1;
  });
  const rifle = valerieRoot.getObjectByName("prop_story_rifle");
  if (rifle) rifle.visible = false;
  if (!shown) {
    const fallback = valerieRoot.getObjectByName("state_intact");
    if (fallback) fallback.visible = true;
    log("Unknown state " + wanted + ", left intact on.");
  }
  valerieKit = kitKey === "bible" ? "damaged" : kitKey;
  document.querySelectorAll("[data-kit]").forEach((b) => {
    b.classList.toggle("active", b.dataset.kit === kitKey);
  });
  const active = valerieRoot.getObjectByName(wanted);
  if (active && kitKey === "nude") {
    active.material = new THREE.MeshStandardMaterial({
      color: 0xd4a574,
      roughness: 0.5,
      metalness: 0.0,
    });
  }
  setStatus(kit.label + " shown.");
  log("State → " + kit.label);
  seatRifle(valerieRoot);
}

async function loadValerie(kitKey) {
  const kit = KITS[kitKey] || KITS.intact;
  if (valerieRoot && valerieRoot.userData.statesFile) {
    showState(kitKey);
    writeSave({ kit: kitKey });
    setStatus(kit.label + " on the shared skeleton.");
    return;
  }
  setStatus("Loading Valerie states…");
  const gltf = await new Promise((resolve, reject) => {
    loader.load(STATES_URL, resolve, undefined, reject);
  });
  if (valerieRoot) scene.remove(valerieRoot);
  gltf.scene.traverse((n) => {
    if (n.isMesh) {
      n.castShadow = true;
      n.receiveShadow = true;
      n.frustumCulled = false;
      const mats = Array.isArray(n.material) ? n.material : [n.material];
      for (const m of mats) {
        if (!m || !m.color) continue;
        const c = m.color;
        if ((c.r + c.g + c.b) / 3 < 0.12) {
          c.r = Math.min(1, c.r * 2.4 + 0.1);
          c.g = Math.min(1, c.g * 2.4 + 0.08);
          c.b = Math.min(1, c.b * 2.4 + 0.06);
        }
      }
    }
  });
  scene.add(gltf.scene);
  valerieRoot = gltf.scene;
  valerieRoot.userData.statesFile = true;
  const names = [];
  gltf.scene.traverse((n) => { if (n.name) names.push(n.name); });
  log("Nodes: " + names.filter((n) => /rifle|tripo|hand/i.test(n)).join(", "));
  valerieRoot.traverse((n) => {
    if (n.isSkinnedMesh && n.skeleton) n.skeleton.pose();
  });
  showState(kitKey);
  fitValerieToTile();
  attachRifle(valerieRoot);
  valerieHook = null;
  writeSave({ kit: kitKey });
  setStatus(kit.label + " ready. Swaps are the static binds, so they do not stretch.");
  log("States loaded: intact, damaged, underwear, nude.");
}

function makeFallbackRifle() {
  const g = new THREE.Group();
  g.name = "held_rifle";
  const metal = new THREE.MeshStandardMaterial({ color: 0x23262b, metalness: 0.55, roughness: 0.4 });
  const stock = new THREE.MeshStandardMaterial({ color: 0x3a342c, roughness: 0.75 });
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.013, 0.46, 8), metal);
  barrel.rotation.x = Math.PI / 2;
  barrel.position.set(0, 0.03, 0.3);
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.038, 0.055, 0.2), metal);
  body.position.set(0, 0.01, 0.04);
  const grip = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.07, 0.028), stock);
  grip.position.set(0, -0.035, 0);
  grip.name = "grip";
  const butt = new THREE.Mesh(new THREE.BoxGeometry(0.032, 0.07, 0.12), stock);
  butt.position.set(0, 0.01, -0.14);
  const muzzle = new THREE.Object3D();
  muzzle.name = "muzzle";
  muzzle.position.set(0, 0.03, 0.54);
  g.add(barrel, body, grip, butt, muzzle);
  g.userData.muzzle = muzzle;
  return g;
}

function poseFingers(root, curl) {
  if (!root) return;
  const names = ["finger_thumb", "finger_index", "finger_middle", "finger_ring", "finger_pinky"];
  root.traverse((n) => {
    if (!n.isBone) return;
    const base = names.find((name) => n.name === name || n.name === name + "2");
    if (!base) return;
    n.rotation.set(0.4 * curl, -1.2 * curl, 0.1 * curl);
  });
  root.traverse((n) => {
    if (n.isSkinnedMesh && n.skeleton) n.skeleton.update();
  });
}

function seatRifle(root, pose) {
  if (!root) return;
  let rifle = root.userData.rifle;
  if (!rifle) {
    root.traverse((n) => {
      if (!rifle && n.name === "tripo_rifle") rifle = n;
    });
  }
  if (!rifle) return;
  rifle.visible = true;
  root.attach(rifle);
  root.userData.rifle = rifle;
  const mesh = root.getObjectByName("state_" + (valerieKit === "bible" ? "damaged" : valerieKit))
    || root.getObjectByName("state_intact");
  if (!mesh) return;
  mesh.updateWorldMatrix(true, true);
  const box = new THREE.Box3().setFromObject(mesh);
  const size = new THREE.Vector3();
  box.getSize(size);
  const center = box.getCenter(new THREE.Vector3());
  const hand = new THREE.Vector3(
    center.x + size.x * 0.12,
    box.min.y + size.y * 0.46,
    center.z + size.z * 0.02
  );
  root.worldToLocal(hand);
  const s = root.scale.x || 1;
  rifle.scale.setScalar(0.7 / s);
  rifle.rotation.set(0.05, 0.15, 0.05);
  const lift = pose === "aim" ? 0.12 / s : 0;
  rifle.position.set(hand.x, hand.y + lift, hand.z);
  log("Rifle seated at the right hand.");
}

function attachRifle(root) {
  if (!root) return;
  if (root.userData.rifle) return;
  // Hide the geometric stand-in
  root.traverse((n) => {
    if (n.name && n.name.startsWith("held_rifle_mesh")) n.visible = false;
  });
  if (tripoRifleTemplate) {
    const rifle = tripoRifleTemplate.clone(true);
    rifle.name = "tripo_rifle";
    rifle.traverse((n) => {
      if (n.isMesh) {
        n.castShadow = true;
        n.frustumCulled = false;
      }
    });
    root.add(rifle);
    root.userData.rifle = rifle;
    seatRifle(root);
    log("Tripo rifle loaded.");
    return;
  }
  log("Tripo rifle template missing.");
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
  fire.position.set(0, 0.45, 0);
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

function paintRanges() {
  const highlights = new Map();
  const v = units.find((u) => u.id === "valerie");
  if (v && v.hp > 0 && phase === "player" && !valerieMoved) {
    const flood = moveFlood(board, units, v, v.move);
    for (const i of flood.keys()) highlights.set(i, "move");
  }
  if (v && v.hp > 0 && phase === "player" && !valerieActed) {
    for (const e of living(units, "enemy")) {
      if (manhattan(v, e) <= v.atkRange) highlights.set(idx(e.x, e.y), "atk");
    }
  }
  if (ambushTile) highlights.set(idx(ambushTile.x, ambushTile.y), "ambush");
  buildTacticsGrid(highlights);
}

function setMode(next) {
  mode = next;
  modeLabel.textContent = next === "hub" ? "Camp hub" : "Forest Ridge";
  document.getElementById("hub-actions").hidden = next !== "hub";
  document.getElementById("tactics-actions").hidden = next !== "tactics";
  if (next === "hub") {
    scene.fog = new THREE.Fog(0x1a1520, 18, 40);
    scene.background = new THREE.Color(0x1a1520);
    camera.position.set(2.4, 1.8, 4.2);
    controls.target.set(0, 0.9, 0);
    buildHubGround();
    if (valerieRoot) valerieRoot.position.set(0, valerieRoot.position.y, 0);
    for (const m of enemyMeshes.values()) m.visible = false;
    controls.update();
    turnEl.textContent = "Evening — camp";
  } else {
    units = defaultUnits();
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
    controls.target.set(focus.x, 0, focus.z);
    camera.position.set(focus.x, 9, focus.z + 8);
    controls.update();
    fitValerieToTile();
    placeValerieOnTile(spawn.x, spawn.y, 1, 0);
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

function showPct(n) {
  pctEl.textContent = n + "%";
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
}

function checkEnd() {
  if (!living(units, "enemy").length) {
    log("Ridge clear. Extract unlocked.");
    turnEl.textContent = "Victory — return to camp";
    writeSave({ loyalty: save.loyalty + 1 });
    loyaltyEl.textContent = String(loadSave().loyalty || save.loyalty + 1);
    return "win";
  }
  const v = units.find((u) => u.id === "valerie");
  if (!v || v.hp <= 0) {
    log("Valerie is down. Retreat to camp.");
    turnEl.textContent = "Defeat";
    return "lose";
  }
  return null;
}

function lerpMove(obj, from, to, seconds, onDone) {
  const start = performance.now();
  const a = worldOf(from.x, from.y);
  const b = worldOf(to.x, to.y);
  locInput.x = Math.sign(b.x - a.x);
  locInput.z = Math.sign(b.z - a.z);
  function step(now) {
    const t = Math.min(1, (now - start) / (seconds * 1000));
    const x = a.x + (b.x - a.x) * t;
    const z = a.z + (b.z - a.z) * t;
    obj.position.x = x;
    obj.position.z = z;
    obj.rotation.y = Math.atan2(b.x - a.x, b.z - a.z);
    if (t < 1) requestAnimationFrame(step);
    else {
      locInput.x = 0;
      locInput.z = 0;
      onDone();
    }
  }
  requestAnimationFrame(step);
}

function fireAt(attacker, target) {
  const rangeTiles = manhattan(attacker, target);
  const pct = hitChance({ attacker, target, board, rangeTiles });
  showPct(pct);
  log(`${attacker.name} fires at ${target.name} — ${pct}%`);
  const dx = target.x - attacker.x;
  const dy = target.y - attacker.y;
  if (attacker.id === "valerie" && valerieRoot) {
    locInput.attack = true;
    valerieRoot.rotation.y = Math.atan2(dx, dy);
    seatRifle(valerieRoot, "aim");
    const from = muzzleWorld(valerieRoot);
    const to = new THREE.Vector3();
    const w = worldOf(target.x, target.y);
    to.set(w.x, 1.05, w.z);
    spawnShot(from, to);
  }
  setTimeout(() => {
    if (attacker.id === "valerie" && valerieRoot) seatRifle(valerieRoot);
    if (roll(pct)) applyDamage(target, attacker.dmg, attacker.name);
    else log("Miss.");
    locInput.attack = false;
    const end = checkEnd();
    if (!end && attacker.side === "player" && phase === "player") {
      valerieActed = true;
      maybeEndPlayer();
    }
  }, 380);
}

function maybeEndPlayer() {
  if (valerieMoved && valerieActed) startEnemyTurn();
  else {
    turnEl.textContent = valerieMoved ? "Act (Attack / Cover Ambush / Wait)" : "Move or Act";
    paintRanges();
  }
}

function startEnemyTurn() {
  phase = "enemy";
  turnEl.textContent = "Enemy turn";
  const queue = living(units, "enemy");
  busy = true;
  function next(i) {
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
    if (ambushTile && manhattan(e, ambushTile) === 0) {
      const v = units.find((u) => u.id === "valerie");
      log("Cover Ambush trips on " + e.name);
      fireAt(v, e);
      ambushTile = null;
      setTimeout(() => {
        if (e.hp <= 0 || checkEnd()) {
          busy = false;
          return;
        }
        actEnemy(e, () => next(i + 1));
      }, 500);
      return;
    }
    actEnemy(e, () => next(i + 1));
  }
  next(0);
}

function actEnemy(e, done) {
  const plan = enemyTurnPlan(board, units, e);
  const mesh = enemyMeshes.get(e.id);
  if (plan.type === "move" && mesh) {
    const from = { x: e.x, y: e.y };
    e.x = plan.tile.x;
    e.y = plan.tile.y;
    const dist = manhattan(from, plan.tile);
    lerpMove(mesh, from, plan.tile, 0.18 * Math.max(1, dist), () => {
      if (plan.thenAttack) fireAt(e, plan.target);
      setTimeout(done, plan.thenAttack ? 500 : 80);
    });
    return;
  }
  if (plan.type === "attack") {
    fireAt(e, plan.target);
    setTimeout(done, 500);
    return;
  }
  done();
}

function onPointer(ev) {
  if (mode !== "tactics" || busy || phase !== "player") return;
  if (ev.target.closest && ev.target.closest("#hud, #log, #top, button")) return;
  pointer.x = (ev.clientX / innerWidth) * 2 - 1;
  pointer.y = -(ev.clientY / innerHeight) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(gridGroup ? gridGroup.children : [], false);
  const hit = hits.find((h) => h.object.userData.tile);
  if (!hit) return;
  const tile = hit.object.userData.tile;
  const v = units.find((u) => u.id === "valerie");
  if (!v || v.hp <= 0) return;

  if (pendingAmbush) {
    ambushTile = { x: tile.x, y: tile.y };
    pendingAmbush = false;
    valerieActed = true;
    log("Cover Ambush set on " + tile.x + "," + tile.y);
    maybeEndPlayer();
    return;
  }

  const enemy = living(units, "enemy").find((e) => e.x === tile.x && e.y === tile.y);
  if (enemy && !valerieActed && manhattan(v, enemy) <= v.atkRange) {
    fireAt(v, enemy);
    return;
  }

  if (!valerieMoved) {
    const flood = moveFlood(board, units, v, v.move);
    if (flood.has(idx(tile.x, tile.y)) && !(tile.x === v.x && tile.y === v.y)) {
      const from = { x: v.x, y: v.y };
      v.x = tile.x;
      v.y = tile.y;
      valerieMoved = true;
      busy = true;
      const dist = manhattan(from, tile);
      lerpMove(valerieRoot, from, tile, 0.16 * dist, () => {
        busy = false;
        log("Valerie to " + tile.x + "," + tile.y + (behindCover(board, v) ? " (in cover)" : ""));
        maybeEndPlayer();
      });
    }
  }
}

let pendingAmbush = false;

async function deploy(kitKey) {
  if (busy) return;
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

document.getElementById("btn-deploy").onclick = () => deploy("intact");
document.getElementById("btn-deploy-nude").onclick = () => deploy("nude");
document.getElementById("btn-camp").onclick = () => setMode("hub");
document.getElementById("btn-talk").onclick = () => {
  const s = writeSave({ loyalty: (loadSave().loyalty || 0) + 1, talks: (loadSave().talks || 0) + 1 });
  save.loyalty = s.loyalty;
  loyaltyEl.textContent = String(s.loyalty);
  log("Talk with Valerie. Loyalty " + s.loyalty + ". Cover partner flag " + (s.loyalty >= 2 ? "ON" : "locked at 2"));
};
document.getElementById("btn-wait").onclick = () => {
  if (mode !== "tactics" || phase !== "player" || busy) return;
  valerieActed = true;
  valerieMoved = true;
  log("Hold position.");
  maybeEndPlayer();
};
document.getElementById("btn-ambush").onclick = () => {
  if (mode !== "tactics" || phase !== "player" || busy || valerieActed) return;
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
});

addEventListener("keydown", (e) => {
  if (e.code === "KeyR") document.getElementById("btn-reset").click();
  if (e.code === "KeyC") document.getElementById("btn-camp").click();
  if (e.code === "KeyG") document.getElementById("btn-deploy").click();
  if (e.code === "KeyN") document.getElementById("btn-deploy-nude").click();
});

function tick() {
  const delta = Math.min(clock.getDelta(), 0.05);
  if (valerieHook) valerieHook.update(delta, locInput);
  locInput.attack = false;
  locInput.hurt = false;
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}

loadValerie("intact")
  .then(() => {
    setMode("hub");
    return new Promise((resolve, reject) => {
      loader.load(TRIPO_RIFLE_URL, resolve, undefined, reject);
    });
  })
  .then((gltf) => {
    tripoRifleTemplate = gltf.scene;
    if (valerieRoot) attachRifle(valerieRoot);
    log("Tripo rifle ready.");
  })
  .catch((err) => {
    setStatus("Serve this folder over http. " + err, true);
  });
tick();
