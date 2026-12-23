# B23 test-route playtest: load gated char_bianca_nude_b23.glb via ?bianca=b23. Does NOT touch the live file.
import asyncio, json, os
from pathlib import Path
from playwright.async_api import async_playwright

O = "/workspace/project2/bianca_repair/evidence/b23/"
BASE = "http://127.0.0.1:8080/"
URL = BASE + "index.html?bianca=b23"  # temporary B23 test route; live button stays on B22
R = {"checks": [], "console_errors": [], "page_errors": []}

def chk(n, ok, d=None):
    R["checks"].append({"name": n, "ok": bool(ok), "detail": d})
    print(("PASS " if ok else "FAIL ") + n, json.dumps(d)[:400] if d is not None else "")

PROBE = """(()=>{
  const r=__cc.valerie(), h=__cc.hook();
  const vis=[]; const names=[];
  r && r.traverse(n=>{
    if(n.isMesh){ names.push(n.name); if(n.visible) vis.push(n.name); }
  });
  const act=h?h.mixer._actions.filter(a=>a.isRunning()&&a.getEffectiveWeight()>0.5).map(a=>a.getClip().name):[];
  const rifle=r && (r.getObjectByName('prop_bianca_rifle')||r.getObjectByName('prop_story_rifle'));
  let tris=0; r && r.traverse(n=>{ if(n.isMesh&&n.visible) tris+=(n.geometry.index?n.geometry.index.count:n.geometry.attributes.position.count)/3; });
  return {
    nudeFile: !!(r&&r.userData.nudeFile),
    biancaFile: !!(r&&r.userData.biancaFile),
    vis, names: names.slice(0,12), clips: act, clipNames: h?h.clipNames:null,
    hasBiancaRifle: !!rifle && rifle.name==='prop_bianca_nude'.replace('nude','rifle') || !!(rifle&&rifle.name==='prop_bianca_rifle'),
    rifleName: rifle?rifle.name:null,
    tris: Math.round(tris),
    hp: document.getElementById('hp-label') && document.getElementById('hp-label').textContent,
    status: document.getElementById('status') && document.getElementById('status').textContent
  };
})()"""

async def main():
    Path(O).mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        )
        ctx = await b.new_context(viewport={"width": 1280, "height": 800})
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: R["page_errors"].append(str(e)))
        pg.on("console", lambda m: R["console_errors"].append(m.text[:300]) if m.type == "error" else None)
        ev = pg.evaluate

        async def shot(n):
            await pg.screenshot(path=O + n + ".png")
            print("shot", n, os.path.getsize(O + n + ".png"))

        async def camp_cam():
            await ev("(()=>{const c=__cc.camera(); c.position.set(1.6,1.45,3.0); if(c.parent){} const t=__cc.valerie(); if(t){ const p=t.position.clone(); p.y+=0.9; c.lookAt(p);} })()")
            await pg.wait_for_timeout(300)

        await pg.goto(URL)
        await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
        await pg.wait_for_timeout(1500)
        # enable 18+
        await pg.click("#btn-adult")
        await pg.wait_for_timeout(200)
        gate = await ev("!document.getElementById('adult-gate').hidden")
        chk("18+ gate opens", gate)
        await pg.click("#adult-yes")
        await pg.wait_for_timeout(400)
        ui = await ev("""({
          btn: document.getElementById('btn-adult').textContent,
          valNudeHidden: document.querySelector('[data-kit=nude]').hidden,
          biancaHidden: document.querySelector('[data-char=bianca]').hidden
        })""")
        chk("18+ ON and Bianca button visible", ui["btn"].endswith("ON") and not ui["biancaHidden"] and not ui["valNudeHidden"], ui)

        await pg.click("[data-char=bianca]")
        # wait until Bianca file is in the scene
        try:
            await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.valerie().userData && __cc.valerie().userData.biancaFile", timeout=120000)
            loaded = True
        except Exception as e:
            loaded = False
            R["page_errors"].append("wait bianca: " + str(e))
        await pg.wait_for_timeout(1500)
        pr = await ev(PROBE)
        chk("Bianca gated file loaded in-game", loaded and pr["biancaFile"] and pr["nudeFile"] and pr["tris"] > 10000, pr)

        await camp_cam()
        # idle
        await ev("""(()=>{
          const h=__cc.hook(); if(!h) return;
          for(const a of h.mixer._actions) a.stop();
          const i=h.mixer._actions.find(a=>a.getClip().name==='idle') || h.mixer._actions[0];
          if(i) i.reset().play();
          if(window.__cc.locInput){ /* locInput is a copy */ }
        })()""")
        # zero locomotion, not aiming
        await ev("(()=>{const inp=document.body;})()")  # no-op; locInput is not exposed as setter
        # locInput is in closure; __cc.locInput() returns a copy. Need to set the live object.
        # There's no setter. hook uses the same locInput object. We can do:
        # But locInput isn't on window. I'll add a note - camp default should be idle already.
        await pg.wait_for_timeout(800)
        await shot("bianca_idle")
        pr_idle = await ev(PROBE)
        chk("idle clip running", "idle" in pr_idle["clips"], pr_idle)

        # aim: FORCE clip like r22 playtest
        await ev("""(()=>{
          const h=__cc.hook(); if(!h) return false;
          for(const a of h.mixer._actions) a.stop();
          const a=h.mixer._actions.find(x=>x.getClip().name==='aim');
          if(!a) return false;
          a.reset().play();
          return true;
        })()""")
        await pg.wait_for_timeout(400)
        # pause on a mid frame so the pose is stable
        await ev("""(()=>{
          const h=__cc.hook(); if(!h) return;
          const a=h.mixer._actions.find(x=>x.isRunning() && x.getClip().name==='aim');
          if(a){ a.time=Math.min(0.5, a.getClip().duration*0.4); a.paused=true; h.mixer.update(0); }
        })()""")
        await pg.wait_for_timeout(300)
        await camp_cam()
        await shot("bianca_aim")
        pr_aim = await ev(PROBE)
        chk("aim clip present/running or paused on mixer", "aim" in (pr_aim.get("clipNames") or []) and pr_aim["biancaFile"], pr_aim)

        chk("no console/page errors", not R["console_errors"] and not R["page_errors"],
            {"console": R["console_errors"], "page": R["page_errors"]})
        await b.close()
    Path(O+"install_playtest.json").write_text(json.dumps(R, indent=2))
    fails = [c["name"] for c in R["checks"] if not c["ok"]]
    print("FAILS", fails)
    print("SHOTS", list(Path(O).glob("*.png")))

asyncio.run(main())
