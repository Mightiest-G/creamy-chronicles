/**
 * three.js hookup for a Meshy GLB.
 * Clips: idle, walk, run, aim, fire (fire = Attack), plus Hurt when present.
 * Aim is held while input.aim is true and she is not moving.
 */
import * as THREE from "three";

function clipKey(name) {
  const raw = (name || "").split("|").pop().trim();
  const lower = raw.toLowerCase();
  if (lower === "fire" || lower.includes("fire")) return "Attack";
  if (lower === "aim" || lower.includes("aim") || lower.includes("shoot") || lower.includes("draw")) return "Aim";
  if (lower.includes("hit") || lower.includes("hurt") || lower.includes("reaction")) return "Hurt";
  if (lower.includes("reload")) return "Reload";
  if (lower.includes("dodge")) return "Dodge";
  if (lower.includes("injured") || lower.includes("limp")) return "Injured";
  if (lower.includes("alert")) return "Alert";
  if (lower.includes("victory")) return "Victory";
  if (lower.includes("idle") || lower.includes("stand")) return "Idle";
  if (lower.includes("run")) return "Run";
  if (lower.includes("walk")) return "Walk";
  if (lower.includes("attack") || lower.includes("slash") || lower.includes("punch")) return "Attack";
  return raw;
}

export function attachMeshyCharacter(gltf, input = { x: 0, z: 0, run: false, attack: false, hurt: false }) {
  const mixer = new THREE.AnimationMixer(gltf.scene);
  const byName = {};
  for (const clip of gltf.animations || []) {
    const action = mixer.clipAction(clip);
    byName[clipKey(clip.name)] = action;
    byName[clip.name.split("|").pop()] = action;
  }
  const idle = byName.Idle || Object.values(byName)[0];
  const walk = byName.Walk || idle;
  const run = byName.Run || walk;
  const attack = byName.Attack || byName.Aim || idle;
  const aim = byName.Aim || null;
  const hurt = byName.Hurt || null;
  if (idle) idle.reset().play();
  let current = idle;
  let attacking = false;
  let hurting = false;

  function fade(next, time = 0.15) {
    if (!next || next === current) return;
    next.reset().play();
    current.crossFadeTo(next, time, false);
    current = next;
  }

  return {
    mixer,
    root: gltf.scene,
    clipNames: (gltf.animations || []).map((c) => c.name),
    hasHurt: Boolean(hurt),
    hasAim: Boolean(byName.Aim),
    update(delta, state = input) {
      mixer.update(delta);
      if (state.hurt && !hurting) {
        hurting = true;
        attacking = false;
        if (hurt) {
          fade(hurt, 0.08);
          hurt.setLoop(THREE.LoopOnce, 1);
          hurt.clampWhenFinished = true;
          const onDone = () => {
            mixer.removeEventListener("finished", onDone);
            hurting = false;
            fade(idle, 0.12);
          };
          mixer.addEventListener("finished", onDone);
          return;
        }
        const root = gltf.scene;
        const base = root.rotation.x;
        root.rotation.x = base + 0.22;
        setTimeout(() => {
          hurting = false;
          root.rotation.x = base;
          fade(idle, 0.08);
        }, 220);
        return;
      }
      if (hurting) return;
      if (state.attack && attack && !attacking) {
        attacking = true;
        fade(attack, 0.08);
        attack.setLoop(THREE.LoopOnce, 1);
        attack.clampWhenFinished = true;
        const onDone = () => {
          mixer.removeEventListener("finished", onDone);
          attacking = false;
          fade(idle, 0.12);
        };
        mixer.addEventListener("finished", onDone);
        return;
      }
      if (attacking) return;
      const moving = Math.hypot(state.x || 0, state.z || 0) > 0.1;
      if (!moving) fade(state.aim && aim ? aim : idle);
      else fade(state.run ? run : walk);
    },
  };
}
