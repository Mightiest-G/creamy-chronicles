# In-game camp-light walk/run proofs: ?bianca=b24 vs live B22, mid-stride,
# front + 3/4, tight inner-thigh and chest crops, morph leak check.
import asyncio, json, os, time
from pathlib import Path
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

O = Path("/workspace/project2/bianca_repair/evidence/b24_motion")
O.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8080/index.html"
R = {"checks": [], "console_errors": [], "page_errors": [], "morphs": {}, "clips": {}}

def chk(n, ok, d=None):
    R["checks"].append({"name": n, "ok": bool(ok), "detail": d})
    print(("PASS " if ok else "FAIL ") + n, json.dumps(d, default=str)[:500] if d is not None else "")

# Blender-frame times at 30 fps: t = (frame-1)/30
# walk 40 frames, mid-stride used in tests = f12; opposite ~f32
# run 23 frames, tests used f8; opposite ~f19
POSES = {
    "walk_a": ("walk", 11 / 30, 12),
    "walk_b": ("walk", 31 / 30, 32),
    "run_a": ("run", 7 / 30, 8),
    "run_b": ("run", 18 / 30, 19),
    "idle": ("idle", 39 / 30, 40),
}

VIEWS = {
    # 3/4 from her left — same camp camera as B22/B24 playtests
    "34": {"pos": (1.6, 1.45, 3.0), "look_y": 0.9},
    "front": {"pos": (0.0, 1.45, 3.15), "look_y": 0.9},
    # tight inner thighs
    "thigh_34": {"pos": (0.55, 0.72, 0.95), "look_y": 0.60},
    "thigh_front": {"pos": (0.0, 0.72, 1.05), "look_y": 0.60},
    # tight chest / upper torso (B24 re-UV zone + underarm)
    "chest_34": {"pos": (0.50, 1.28, 0.85), "look_y": 1.16},
    "chest_front": {"pos": (0.05, 1.28, 0.95), "look_y": 1.16},
}

HOLD = """(()=>{
  const h = __cc.hook();
  if (!h) return false;
  if (!h._origUpdate) h._origUpdate = h.update.bind(h);
  const name = arguments[0], t = arguments[1];
  // written from python via template
  return true;
})()"""

POSE_JS = r"""
(p) => {
  const name = p.name, t = p.t;
  const h = __cc.hook();
  if (!h) return {ok:false, why:'no hook'};
  if (!h._origUpdate) h._origUpdate = h.update.bind(h);
  h._frozen = {name, t: Number(t)};
  h.update = function() {
    const fr = h._frozen;
    for (const a of h.mixer._actions) {
      a.stop();
      a.enabled = false;
      a.setEffectiveWeight(0);
    }
    const a = h.mixer._actions.find(x => x.getClip().name === fr.name);
    if (!a) return;
    a.enabled = true;
    a.reset();
    a.setEffectiveWeight(1);
    a.play();
    a.paused = true;
    a.time = Math.min(Math.max(0, fr.t), a.getClip().duration * 0.999);
    h.mixer.update(0);
  };
  h.update();
  const a = h.mixer._actions.find(x => x.getClip().name === name);
  return {
    ok: !!a,
    clip: name,
    time: a ? a.time : null,
    duration: a ? a.getClip().duration : null,
    weight: a ? a.getEffectiveWeight() : null,
    paused: a ? a.paused : null
  };
}
"""

CAM_JS = r"""
(q) => {
  const c = __cc.camera();
  const t = __cc.valerie();
  const p = t ? t.position.clone() : new THREE.Vector3();
  c.position.set(p.x + q.px, q.py, p.z + q.pz);
  const look = p.clone(); look.y = (t ? t.position.y : 0) + q.lookY;
  c.lookAt(look);
  c.updateMatrixWorld(true);
  return {cam:[c.position.x,c.position.y,c.position.z], look:[look.x,look.y,look.z]};
}
"""

MORPH_JS = r"""
() => {
  const r = __cc.valerie();
  const out = [];
  if (!r) return out;
  r.traverse(n => {
    if (!n.morphTargetDictionary || !n.morphTargetInfluences) return;
    const infl = {};
    for (const [k,i] of Object.entries(n.morphTargetDictionary)) {
      const v = n.morphTargetInfluences[i];
      if (Math.abs(v) > 1e-5) infl[k] = +v.toFixed(4);
    }
    out.push({mesh: n.name, nTargets: n.morphTargetInfluences.length, nonzero: infl,
              idle_front: n.morphTargetDictionary.corr_idle_front != null
                ? +n.morphTargetInfluences[n.morphTargetDictionary.corr_idle_front].toFixed(4) : null,
              names: Object.keys(n.morphTargetDictionary)});
  });
  return out;
}
"""

FILE_JS = r"""
() => {
  const r = __cc.valerie();
  const h = __cc.hook();
  return {
    biancaFile: !!(r && r.userData.biancaFile),
    nudeFile: !!(r && r.userData.nudeFile),
    clipNames: h ? h.clipNames : null,
    src: (r && (r.userData.src || r.userData.url)) || null
  };
}
"""

async def boot(pg, route):
    url = BASE + (f"?bianca={route}" if route else "")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
    await pg.wait_for_timeout(800)
    already = await pg.evaluate("() => { const b=document.getElementById('btn-adult'); return !!(b && /ON/.test(b.textContent||'')); }")
    if not already:
        await pg.click("#btn-adult")
        await pg.wait_for_timeout(200)
        await pg.click("#adult-yes")
        await pg.wait_for_timeout(400)
    else:
        # 18+ already on (same context / localStorage); make sure Bianca button is visible
        await pg.wait_for_timeout(200)
    await pg.click("[data-char=bianca]")
    await pg.wait_for_function(
        "window.__cc && __cc.valerie() && __cc.valerie().userData && __cc.valerie().userData.biancaFile",
        timeout=120000,
    )
    await pg.wait_for_timeout(1200)
    # stay in camp / hub so camp lights are on
    await pg.evaluate("""() => {
      const b = document.getElementById('btn-camp');
      if (b) b.click();
    }""")
    await pg.wait_for_timeout(400)
    # hide bulky HUD that can cover the figure, keep it clearly in-game
    await pg.evaluate("""() => {
      for (const id of ['adult-gate','overlay','help']) {
        const e = document.getElementById(id);
        if (e) e.style.display = 'none';
      }
    }""")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        )
        ctx = await b.new_context(viewport={"width": 1280, "height": 800})
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: R["page_errors"].append(str(e)))
        pg.on("console", lambda m: R["console_errors"].append(m.text[:300]) if m.type == "error" else None)

        for tag, route in (("b24", "b24"), ("b22", None)):
            print("==== LOAD", tag, "route", route)
            await boot(pg, route)
            info = await pg.evaluate(FILE_JS)
            chk(f"{tag} Bianca loaded", info.get("biancaFile") and "walk" in (info.get("clipNames") or [])
                and "run" in (info.get("clipNames") or []), info)
            R["clips"][tag] = info
            camp = await pg.evaluate("""() => {
              // camp lights live in the scene; probe by scanning lights
              let n=0, vis=0, kinds=[];
              __cc /* no scene export */;
              return true;
            }""")

            for pose_name, (clip, t, frame) in POSES.items():
                posed = await pg.evaluate(POSE_JS, {"name": clip, "t": t})
                print(" pose", tag, pose_name, posed)
                chk(f"{tag} {pose_name} posed", posed.get("ok") and abs((posed.get("time") or 0) - t) < 0.05, posed)
                # morphs at this pose
                morphs = await pg.evaluate(MORPH_JS)
                R["morphs"].setdefault(tag, {})[pose_name] = morphs
                idle_vals = [m.get("idle_front") for m in morphs if m.get("idle_front") is not None]
                idle_v = idle_vals[0] if idle_vals else None
                if clip == "idle":
                    chk(f"{tag} {pose_name} corr_idle_front on", idle_v is None or idle_v > 0.9, {"idle_front": idle_v, "nonzero": [m["nonzero"] for m in morphs]})
                else:
                    chk(f"{tag} {pose_name} corr_idle_front not leaking", idle_v is None or abs(idle_v) < 0.05, {"idle_front": idle_v, "nonzero": [m["nonzero"] for m in morphs]})
                await pg.wait_for_timeout(120)
                for view, spec in VIEWS.items():
                    px, py, pz = spec["pos"]
                    await pg.evaluate(CAM_JS, {"px": px, "py": py, "pz": pz, "lookY": spec["look_y"]})
                    await pg.wait_for_timeout(80)
                    fn = O / f"{tag}_{pose_name}_{view}.png"
                    await pg.screenshot(path=str(fn))
                    print("  shot", fn.name, fn.stat().st_size)

        await b.close()

    # ----- side-by-side sheets -----
    def load(p):
        im = Image.open(p).convert("RGB")
        return im

    def label(im, text):
        d = ImageDraw.Draw(im)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
            font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        except Exception:
            font = ImageFont.load_default(); font_s = font
        # bar
        bar_h = 36
        out = Image.new("RGB", (im.width, im.height + bar_h), (20, 20, 20))
        out.paste(im, (0, bar_h))
        d = ImageDraw.Draw(out)
        d.rectangle([0, 0, out.width, bar_h], fill=(20, 20, 20))
        d.text((12, 7), text, fill=(255, 255, 255), font=font)
        return out

    def sheet(paths_labels, out, cols):
        imgs = [label(load(p), t) for p, t in paths_labels if Path(p).exists()]
        if not imgs:
            return
        w, h = imgs[0].size
        imgs = [im.resize((w, h)) for im in imgs]
        rows = (len(imgs) + cols - 1) // cols
        gap = 8
        canvas = Image.new("RGB", (cols * w + (cols + 1) * gap, rows * h + (rows + 1) * gap), (12, 12, 12))
        for i, im in enumerate(imgs):
            r, c = divmod(i, cols)
            canvas.paste(im, (gap + c * (w + gap), gap + r * (h + gap)))
        canvas.save(out, quality=92)
        print("SHEET", out, canvas.size, os.path.getsize(out))

    # full-body mid-stride sheets (front + 3/4, B22 vs B24)
    for pose in ("walk_a", "walk_b", "run_a", "run_b", "idle"):
        pairs = []
        for view, vlab in (("front", "front"), ("34", "3/4")):
            for tag, tlab in (("b22", "B22"), ("b24", "B24")):
                p = O / f"{tag}_{pose}_{view}.png"
                pairs.append((p, f"{tlab}  {pose}  {vlab}"))
        sheet(pairs, O / f"sheet_{pose}_body.jpg", 4)

    # tight thigh and chest sheets
    for zone, zlab in (("thigh", "inner thighs"), ("chest", "chest / underarm")):
        for pose in ("walk_a", "walk_b", "run_a", "run_b", "idle"):
            pairs = []
            for view, vlab in (("front", "front"), ("34", "3/4")):
                for tag, tlab in (("b22", "B22"), ("b24", "B24")):
                    p = O / f"{tag}_{pose}_{zone}_{view}.png"
                    pairs.append((p, f"{tlab}  {pose}  {zlab} {vlab}"))
            sheet(pairs, O / f"sheet_{pose}_{zone}.jpg", 4)

    # overview contact: walk_a and run_a 3/4 + tight
    overview = []
    for pose in ("walk_a", "run_a"):
        for view in ("34", "front", "thigh_34", "chest_34"):
            for tag in ("b22", "b24"):
                overview.append((O / f"{tag}_{pose}_{view}.png", f"{tag} {pose} {view}"))
    # too many; make two overview sheets
    sheet(
        [(O / f"{t}_{p}_{v}.png", f"{t.upper()} {p} {v}")
         for p in ("walk_a", "walk_b")
         for v in ("front", "34")
         for t in ("b22", "b24")],
        O / "sheet_walk_body_all.jpg", 4,
    )
    sheet(
        [(O / f"{t}_{p}_{v}.png", f"{t.upper()} {p} {v}")
         for p in ("run_a", "run_b")
         for v in ("front", "34")
         for t in ("b22", "b24")],
        O / "sheet_run_body_all.jpg", 4,
    )
    sheet(
        [(O / f"{t}_{p}_{v}.png", f"{t.upper()} {p} {v}")
         for p in ("walk_a", "run_a")
         for v in ("thigh_front", "thigh_34", "chest_front", "chest_34")
         for t in ("b22", "b24")],
        O / "sheet_walkrun_tight.jpg", 4,
    )

    fails = [c["name"] for c in R["checks"] if not c["ok"]]
    R["fails"] = fails
    (O / "motion_playtest.json").write_text(json.dumps(R, indent=2, default=str))
    print("FAILS", fails)
    print("DONE")

asyncio.run(main())
