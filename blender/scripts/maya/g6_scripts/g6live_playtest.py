#!/usr/bin/env python3
"""F4h in-game playtest vs walking textured M12 ref. Run from /tmp. Rifle visible. No live Maya install."""
import asyncio, os, json
from pathlib import Path
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont

O = Path("/workspace/project2/maya_repair/work/g6/preview/live/playtest")
O.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8080/"
ROUTES = [("m12", "index.html?maya=m12"), ("live", "index.html")]
R = {"checks": [], "console_errors": [], "page_errors": [], "per_route": {}}

def chk(n, ok, d=None):
    R["checks"].append({"name": n, "ok": bool(ok), "detail": d})
    print(("PASS " if ok else "FAIL ") + n, json.dumps(d)[:500] if d is not None else "", flush=True)

CAM_FN = r'''((view)=>{
  const t=__cc.valerie();
  let L=null,R=null,C=null,RH=null,HP=null;
  t.traverse(n=>{
    if(n.name==='mixamorigLeftShoulder') L=n;
    if(n.name==='mixamorigRightShoulder') R=n;
    if(n.name==='mixamorigSpine2' || n.name==='mixamorigHips') C=C||n;
    if(n.name==='mixamorigRightHand') RH=n;
    if(n.name==='mixamorigHips') HP=n;
  });
  const w=o=>{const e=o.matrixWorld.elements; return [e[12],e[13],e[14]];};
  const l=w(L), r=w(R), hip=w(C||t);
  const cx=(l[0]+r[0])/2, cy=(l[1]+r[1])/2, cz=(l[2]+r[2])/2;
  const rx=r[0]-l[0], rz=r[2]-l[2];
  const rlen=Math.hypot(rx,rz)||1;
  const ux=rx/rlen, uz=rz/rlen;
  let fx=uz, fz=-ux;
  const fl=Math.hypot(fx,fz)||1; fx/=fl; fz/=fl;
  const cam=__cc.camera();
  let dist=3.15, height=1.50, lx=cx, ly=cy+0.05, lz=cz;
  if(view==='front'){
    dist=3.15; height=1.50;
    cam.position.set(cx + fx*dist, height, cz + fz*dist);
  } else if(view==='threequarter'){
    dist=3.15; height=1.50;
    const qdx=(fx+ux*0.9), qdz=(fz+uz*0.9);
    const ql=Math.hypot(qdx,qdz)||1;
    cam.position.set(cx + (qdx/ql)*dist, height, cz + (qdz/ql)*dist);
  } else if(view==='neck'){
    dist=0.85; height=cy+0.18; ly=cy+0.18;
    cam.position.set(cx + fx*dist, height, cz + fz*dist);
  } else if(view==='chest'){
    dist=0.90; height=cy-0.02; ly=cy-0.08;
    cam.position.set(cx + fx*dist, height, cz + fz*dist);
  } else if(view==='underarm'){
    dist=0.95; height=cy-0.02; ly=cy-0.02;
    const qdx=(fx - ux*0.75), qdz=(fz - uz*0.75);
    const ql=Math.hypot(qdx,qdz)||1;
    cam.position.set(cx + (qdx/ql)*dist, height, cz + (qdz/ql)*dist);
  } else if(view==='back'){
    dist=1.15; height=cy+0.06; ly=cy-0.02;
    cam.position.set(cx - fx*dist, height, cz - fz*dist);
  } else if(view==='hands'){
    const h=RH?w(RH):[cx+ux*0.25, cy-0.25, cz];
    lx=h[0]; ly=h[1]; lz=h[2];
    dist=0.55; height=h[1]+0.08;
    cam.position.set(h[0] + fx*0.25 + ux*0.35, height, h[2] + fz*0.25 + uz*0.35);
  }
  else if(view==='ual_tight' || view==='uar_tight'){
    const s=(view==='ual_tight')?l:r; const sg=(view==='ual_tight')?-1:1;
    lx=s[0]-ux*sg*0.02; ly=s[1]-0.13; lz=s[2]-0.0;
    const qdx=(fx + ux*sg*1.1), qdz=(fz + uz*sg*1.1); const ql=Math.hypot(qdx,qdz)||1;
    cam.position.set(lx + (qdx/ql)*0.42, ly-0.04, lz + (qdz/ql)*0.42);
  } else if(view==='crotch_tight'){
    const hp=HP?w(HP):[cx,cy-0.55,cz];
    lx=hp[0]; ly=hp[1]-0.10; lz=hp[2];
    cam.position.set(lx + fx*0.42, ly-0.03, lz + fz*0.42);
  }
  else if(view==='inner_front'){
    dist=0.85; height=cy-0.55; ly=cy-0.62;
    cam.position.set(cx + fx*dist, height, cz + fz*dist);
  } else if(view==='inner_below'){
    dist=0.35; height=cy-1.05; ly=cy-0.62;
    cam.position.set(cx + fx*dist, height, cz + fz*dist);
  }
  cam.lookAt(lx, ly, lz);
  return {cx,cy,cz,fx,fz,view};
})'''

POSE_JS = {
    "idle": """(()=>{const h=__cc.hook(); if(!h) return false; for(const a of h.mixer._actions) a.stop(); const a=h.mixer._actions.find(x=>x.getClip().name==='idle'); if(!a) return false; a.reset().play(); a.time=Math.min(1.3, a.getClip().duration*0.45); a.paused=true; h.mixer.update(0); return true;})()""",
    "walk": """(()=>{const h=__cc.hook(); if(!h) return false; for(const a of h.mixer._actions) a.stop(); const a=h.mixer._actions.find(x=>x.getClip().name==='walk'); if(!a) return false; a.reset().play(); a.time=Math.min(0.56, a.getClip().duration*0.42); a.paused=true; h.mixer.update(0); return true;})()""",
    "aim": """(()=>{const h=__cc.hook(); if(!h) return false; for(const a of h.mixer._actions) a.stop(); const a=h.mixer._actions.find(x=>x.getClip().name==='aim'); if(!a) return false; a.reset().play(); a.time=Math.min(2.06, a.getClip().duration*0.66); a.paused=true; h.mixer.update(0); return true;})()""",
}

RIFLE_JS = """(()=>{const r=__cc.valerie(); let n=0, vis=0, names=[]; r&&r.traverse(o=>{const nm=o.name||''; if(/rifle|Rifle|grip/i.test(nm)){ n++; if(o.visible) vis++; names.push({name:nm,vis:!!o.visible,parent:o.parent&&o.parent.name}); }}); return {n,vis,names};})()"""

PROBE = """(()=>{
  const r=__cc.valerie(), h=__cc.hook();
  let morphs=[];
  r && r.traverse(n=>{
    if(n.isMesh && n.morphTargetDictionary && n.morphTargetInfluences){
      const d={};
      for(const [k,i] of Object.entries(n.morphTargetDictionary)) d[k]=+n.morphTargetInfluences[i].toFixed(4);
      morphs.push({name:n.name, d});
    }
  });
  const act=h?h.mixer._actions.filter(a=>a.isRunning()||a.paused).map(a=>({
    name:a.getClip().name, w:+a.getEffectiveWeight().toFixed(3), paused:!!a.paused, t:+a.time.toFixed(3)
  })):[];
  let textured=false, rough=null;
  r && r.traverse(n=>{
    if(n.isMesh && n.material){
      const mats=Array.isArray(n.material)?n.material:[n.material];
      for(const m of mats){
        if(m && m.map) textured=true;
        if(m && m.roughness!=null) rough=m.roughness;
      }
    }
  });
  return {
    mayaFile: !!(r&&r.userData.mayaFile),
    mayaRoute: r&&r.userData.mayaRoute,
    clips: act, clipNames: h?h.clipNames:null,
    status: document.getElementById('status') && document.getElementById('status').textContent,
    morphs, mayaCorr: r && r.userData.mayaCorr, textured, rough
  };
})()"""

WIDE = ("front", "threequarter")
CROPS = ("neck", "chest", "underarm", "back", "hands", "inner_front", "inner_below", "ual_tight", "uar_tight", "crotch_tight")

async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        for tag, path in ROUTES:
            ctx=await b.new_context(viewport={"width":1280,"height":800})
            pg=await ctx.new_page()
            errs=[]
            page_errs=[]
            pg.on("pageerror", lambda e, page_errs=page_errs: page_errs.append(str(e)))
            pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type=="error" else None)
            await pg.goto(BASE+path)
            await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
            on=await pg.evaluate("document.getElementById('btn-adult').textContent.endsWith('ON')")
            if not on:
                await pg.click("#btn-adult"); await pg.wait_for_timeout(200); await pg.click("#adult-yes")
            if tag=="live":
                # default flow: no ?maya= ; click the Maya (nude) character button
                await pg.wait_for_selector('[data-char="maya"]', state="visible", timeout=30000)
                await pg.click('[data-char="maya"]')
            await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.valerie().userData && __cc.valerie().userData.mayaFile", timeout=120000)
            await pg.wait_for_timeout(500)
            info=await pg.evaluate(PROBE)
            print("loaded", tag, info)
            chk(f"{tag}_loaded", info.get("mayaFile") and (info.get("mayaRoute")==tag or (tag=="live" and info.get("mayaRoute") in (None,"","null"))), info)
            chk(f"{tag}_clips", bool(info.get("clipNames")) and set(["idle","walk","aim"]).issubset(set(info.get("clipNames") or [])), info.get("clipNames"))
            chk(f"{tag}_textured", bool(info.get("textured")), {"textured":info.get("textured"), "rough":info.get("rough")})
            R["per_route"][tag]={"load":info, "console_errors":errs, "page_errors":page_errs, "poses":{}}
            for pose in ("idle","walk","aim"):
                okp=await pg.evaluate(POSE_JS[pose])
                chk(f"{tag}_{pose}_pose", bool(okp), {"ok":okp})
                await pg.wait_for_timeout(1100)
                rifle=await pg.evaluate(RIFLE_JS)
                print(tag, pose, "rifle", rifle)
                chk(f"{tag}_{pose}_rifle_visible", (rifle.get("vis") or 0) >= 1, rifle)
                morph=await pg.evaluate("(()=>{const r=__cc.valerie(); let m=null; r.traverse(n=>{if(n.morphTargetDictionary&&n.morphTargetDictionary.f4a_idle_corr!=null)m=+n.morphTargetInfluences[n.morphTargetDictionary.f4a_idle_corr].toFixed(3)}); return {m,c:r.userData.mayaCorr};})()")
                print(tag, pose, morph)
                R["per_route"][tag]["poses"][pose]={"morph":morph,"rifle":rifle}
                if tag=="never":
                    mv = morph.get("m")
                    if pose=="idle":
                        chk("f4h_idle_corr_on", (mv if mv is not None else 0) > 0.8, morph)
                    else:
                        chk("f4h_corr_off_"+pose, (mv if mv is not None else 1) < 0.2, morph)
                views = list(WIDE) + (list(CROPS) if pose in ("idle","aim") else [])
                for view in views:
                    caminfo=await pg.evaluate(f"{CAM_FN}('{view}')")
                    await pg.wait_for_timeout(250)
                    fn=O/f"{tag}_{pose}_{view}.png"
                    await pg.screenshot(path=str(fn))
                    print("shot", fn.name, os.path.getsize(fn))
            R["console_errors"].extend([{"route":tag,"msg":e} for e in errs])
            R["page_errors"].extend([{"route":tag,"msg":e} for e in page_errs])
            chk(f"{tag}_zero_console", len(errs)==0 and len(page_errs)==0, {"console":errs,"page":page_errs})
            await ctx.close()
        await b.close()

    try:
        font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except Exception:
        font=ImageFont.load_default()

    def sbs(tags, labels, pose, view, outname):
        imgs=[Image.open(O/f"{tag}_{pose}_{view}.png").convert("RGB") for tag in tags]
        w,h=imgs[0].size; pad,header=8,36
        canvas=Image.new("RGB",(w*len(imgs)+pad*(len(imgs)+1), h+header+pad*2),(18,18,20))
        draw=ImageDraw.Draw(canvas)
        for i,(im,lab) in enumerate(zip(imgs,labels)):
            x=pad+i*(w+pad); canvas.paste(im,(x,header+pad)); draw.text((x+10,8),lab,fill=(240,240,240),font=font)
        outp=O/outname
        canvas.save(outp, quality=92)
        print("sbs", outp.name, os.path.getsize(outp))

    def tight_crop(im):
        # drop HUD (top ~48px, bottom UI ~80px) and side margins, then a tighter center
        w,h=im.size
        top, bot, side = 52, 90, 180
        box=(side, top, w-side, h-bot)
        return im.crop(box)

    for pose in ("idle","walk","aim"):
        for view in WIDE:
            sbs(("m12","live"), [f"M12 (walking ref) {pose} {view}", f"LIVE {pose} {view}"], pose, view, f"sbs_{pose}_{view}.png")
    for pose in ("idle","aim"):
        for view in CROPS:
            sbs(("m12","live"), [f"M12 {pose} {view}", f"LIVE {pose} {view}"], pose, view, f"sbs_{pose}_{view}.png")
            # HUD-cropped tight companions
            imgs=[tight_crop(Image.open(O/f"{tag}_{pose}_{view}.png").convert("RGB")) for tag in ("m12","live")]
            w,h=imgs[0].size; pad,header=8,36
            canvas=Image.new("RGB",(w*2+pad*3, h+header+pad*2),(18,18,20))
            draw=ImageDraw.Draw(canvas)
            for i,(im,lab) in enumerate(zip(imgs,[f"M12 {pose} {view} tight", f"LIVE {pose} {view} tight"])):
                x=pad+i*(w+pad); canvas.paste(im,(x,header+pad)); draw.text((x+10,8),lab,fill=(240,240,240),font=font)
            outp=O/f"sbs_{pose}_{view}_tight.png"
            canvas.save(outp, quality=92)
            print("sbs tight", outp.name, os.path.getsize(outp))

    n_fail=sum(1 for c in R["checks"] if not c["ok"])
    R["n_fail"]=n_fail
    (O/"live_playtest.json").write_text(json.dumps(R, indent=2))
    print("PLAYTEST_DONE fail", n_fail)

asyncio.run(main())
