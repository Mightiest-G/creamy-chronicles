# Tighter in-game crops (narrow FOV, HUD hidden) for thighs and chest. B24 vs B22.
import asyncio, os
from pathlib import Path
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

O = Path("/workspace/project2/bianca_repair/evidence/b24_motion")
BASE = "http://127.0.0.1:8080/index.html"

POSES = {
    "walk_a": ("walk", 11 / 30),
    "walk_b": ("walk", 31 / 30),
    "run_a": ("run", 7 / 30),
    "run_b": ("run", 18 / 30),
    "idle": ("idle", 39 / 30),
}
# tighter: smaller fov, closer
VIEWS = {
    "thigh_34":  {"pos": (0.32, 0.64, 0.52), "look_y": 0.62, "fov": 28},
    "thigh_front": {"pos": (0.0, 0.64, 0.58), "look_y": 0.62, "fov": 28},
    "chest_34":  {"pos": (0.28, 1.18, 0.46), "look_y": 1.16, "fov": 26},
    "chest_front": {"pos": (0.02, 1.18, 0.52), "look_y": 1.16, "fov": 26},
}

POSE_JS = """
(p) => {
  const h = __cc.hook();
  if (!h) return {ok:false};
  if (!h._origUpdate) h._origUpdate = h.update.bind(h);
  h._frozen = {name:p.name, t:Number(p.t)};
  h.update = function() {
    const fr = h._frozen;
    for (const a of h.mixer._actions) { a.stop(); a.enabled=false; a.setEffectiveWeight(0); }
    const a = h.mixer._actions.find(x => x.getClip().name === fr.name);
    if (!a) return;
    a.enabled = true; a.reset(); a.setEffectiveWeight(1); a.play(); a.paused = true;
    a.time = Math.min(Math.max(0, fr.t), a.getClip().duration*0.999);
    h.mixer.update(0);
  };
  h.update();
  return {ok:true};
}
"""
CAM_JS = """
(q) => {
  const c = __cc.camera();
  const t = __cc.valerie();
  const p = t ? t.position.clone() : new THREE.Vector3();
  c.fov = q.fov; c.updateProjectionMatrix();
  c.position.set(p.x + q.px, q.py, p.z + q.pz);
  const look = p.clone(); look.y = (t ? t.position.y : 0) + q.lookY;
  c.lookAt(look); c.updateMatrixWorld(true);
  return true;
}
"""

async def boot(pg, route):
    url = BASE + (f"?bianca={route}" if route else "")
    await pg.goto(url, wait_until="domcontentloaded")
    await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
    await pg.wait_for_timeout(600)
    already = await pg.evaluate("() => { const b=document.getElementById('btn-adult'); return !!(b && /ON/.test(b.textContent||'')); }")
    if not already:
        await pg.click("#btn-adult"); await pg.wait_for_timeout(200)
        await pg.click("#adult-yes"); await pg.wait_for_timeout(400)
    await pg.click("[data-char=bianca]")
    await pg.wait_for_function(
        "window.__cc && __cc.valerie() && __cc.valerie().userData && __cc.valerie().userData.biancaFile",
        timeout=120000)
    await pg.wait_for_timeout(800)
    await pg.evaluate("""() => {
      const b = document.getElementById('btn-camp'); if (b) b.click();
      for (const id of ['adult-gate','overlay','top','hud','log','pct','hint']) {
        const e = document.getElementById(id); if (e) e.style.display = 'none';
      }
    }""")
    await pg.wait_for_timeout(200)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        )
        ctx = await b.new_context(viewport={"width": 1280, "height": 800})
        pg = await ctx.new_page()
        for tag, route in (("b24", "b24"), ("b22", None)):
            print("LOAD", tag)
            await boot(pg, route)
            for pose_name, (clip, t) in POSES.items():
                await pg.evaluate(POSE_JS, {"name": clip, "t": t})
                await pg.wait_for_timeout(80)
                for view, spec in VIEWS.items():
                    px,py,pz = spec["pos"]
                    await pg.evaluate(CAM_JS, {"px":px,"py":py,"pz":pz,"lookY":spec["look_y"],"fov":spec["fov"]})
                    await pg.wait_for_timeout(60)
                    fn = O / f"{tag}_{pose_name}_{view}.png"
                    await pg.screenshot(path=str(fn))
                    print(" shot", fn.name, fn.stat().st_size)
        await b.close()

    def label(im, text):
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
        except Exception:
            font = ImageFont.load_default()
        bar_h = 36
        out = Image.new("RGB", (im.width, im.height + bar_h), (20, 20, 20))
        out.paste(im.convert("RGB"), (0, bar_h))
        d = ImageDraw.Draw(out)
        d.text((12, 7), text, fill=(255, 255, 255), font=font)
        return out

    def sheet(items, out, cols):
        imgs = [label(Image.open(p), t) for p,t in items if Path(p).exists()]
        if not imgs: return
        w,h = imgs[0].size
        imgs = [im.resize((w,h)) for im in imgs]
        rows = (len(imgs)+cols-1)//cols
        gap=8
        canvas=Image.new("RGB",(cols*w+(cols+1)*gap, rows*h+(rows+1)*gap),(12,12,12))
        for i,im in enumerate(imgs):
            r,c=divmod(i,cols)
            canvas.paste(im,(gap+c*(w+gap), gap+r*(h+gap)))
        canvas.save(out, quality=92)
        print("SHEET", out, canvas.size)

    for zone, zlab in (("thigh","inner thighs"),("chest","chest / underarm")):
        for pose in ("walk_a","walk_b","run_a","run_b","idle"):
            pairs=[]
            for view,vlab in (("front","front"),("34","3/4")):
                for tag,tlab in (("b22","B22"),("b24","B24")):
                    pairs.append((O/f"{tag}_{pose}_{zone}_{view}.png", f"{tlab}  {pose}  {zlab} {vlab}"))
            sheet(pairs, O/f"sheet_{pose}_{zone}.jpg", 4)
    sheet(
        [(O/f"{t}_{p}_{v}.png", f"{t.upper()} {p} {v}")
         for p in ("walk_a","run_a")
         for v in ("thigh_front","thigh_34","chest_front","chest_34")
         for t in ("b22","b24")],
        O/"sheet_walkrun_tight.jpg", 4)
    print("DONE tight")

asyncio.run(main())
