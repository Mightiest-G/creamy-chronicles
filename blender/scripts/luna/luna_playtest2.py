#!/usr/bin/env python3
"""Luna pilot in-game playtest on the local test server (port 8091). 5 checks x 4 routes. Screenshots for sheets."""
import asyncio, os, json
from pathlib import Path
from playwright.async_api import async_playwright
O = Path("/workspace/project2/cast300k/luna/preview/ingame"); O.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8091/"
ROUTES = ["intact", "damaged", "underwear", "nude"]
ADULT = {"underwear", "nude"}
R = {"checks": [], "per_route": {}}
def chk(n, ok, d=None):
    R["checks"].append({"name": n, "ok": bool(ok), "detail": d}); print(("PASS " if ok else "FAIL ") + n, json.dumps(d)[:300] if d is not None else "", flush=True)
CAM_FN = r'''((view)=>{
  const t=__cc.valerie(); let L=null,R=null,RH=null,LH=null,HP=null;
  t.traverse(n=>{ if(n.name==='mixamorigLeftShoulder') L=n; if(n.name==='mixamorigRightShoulder') R=n; if(n.name==='mixamorigRightHand') RH=n; if(n.name==='mixamorigLeftHand') LH=n; if(n.name==='mixamorigHips') HP=n; });
  const w=o=>{const e=o.matrixWorld.elements; return [e[12],e[13],e[14]];};
  const l=w(L), r=w(R), hp=w(HP);
  const cx=(l[0]+r[0])/2, cy=(l[1]+r[1])/2, cz=(l[2]+r[2])/2;
  let ux=r[0]-l[0], uz=r[2]-l[2]; const rl=Math.hypot(ux,uz)||1; ux/=rl; uz/=rl;
  const fx=uz, fz=-ux; const cam=__cc.camera();
  const H=t.userData.fitH||1.85; let lx=hp[0], ly=H*0.52, lz=hp[2];
  if(view==='front') cam.position.set(hp[0]+fx*3.3, H*0.55, hp[2]+fz*3.3);
  else if(view==='back') cam.position.set(hp[0]-fx*3.3, H*0.55, hp[2]-fz*3.3);
  else if(view==='side') cam.position.set(hp[0]+ux*3.3, H*0.55, hp[2]+uz*3.3);
  else if(view==='underarm'){ lx=cx; ly=cy-0.05; lz=cz; const qx=fx-ux*0.75, qz=fz-uz*0.75, q=Math.hypot(qx,qz); cam.position.set(cx+qx/q*0.95, cy-0.03, cz+qz/q*0.95); }
  else if(view==='ual_tight'||view==='uar_tight'){ const s=view==='ual_tight'?l:r, sg=view==='ual_tight'?-1:1; lx=s[0]; ly=s[1]-0.14; lz=s[2]; const qx=fx+ux*sg*1.1, qz=fz+uz*sg*1.1, q=Math.hypot(qx,qz); cam.position.set(lx+qx/q*0.45, ly-0.04, lz+qz/q*0.45); }
  else if(view==='hands'){ const a=w(RH), b=w(LH); lx=(a[0]+b[0])/2; ly=(a[1]+b[1])/2; lz=(a[2]+b[2])/2; cam.position.set(lx+fx*0.9, ly+0.12, lz+fz*0.9); }
  else if(view==='crotch_tight'){ lx=hp[0]; ly=hp[1]-0.10; lz=hp[2]; cam.position.set(lx+fx*0.5, ly-0.02, lz+fz*0.5); }
  cam.lookAt(lx,ly,lz); return true; })'''
def pose_js(clip, t):
    if clip == "rest":
        return "(()=>{const h=__cc.hook(); if(h) for(const a of h.mixer._actions) a.stop(); const R_=__cc.valerie(); const P_=R_.position.clone(), Q_=R_.quaternion.clone(), S_=R_.scale.clone(); R_.position.set(0,0,0); R_.quaternion.identity(); R_.scale.set(1,1,1); R_.updateMatrixWorld(true); R_.traverse(n=>{if(n.isSkinnedMesh) n.skeleton.pose();}); R_.position.copy(P_); R_.quaternion.copy(Q_); R_.scale.copy(S_); R_.updateMatrixWorld(true); return true;})()"
    return "(()=>{const h=__cc.hook(); if(!h) return false; for(const a of h.mixer._actions) a.stop(); const a=h.mixer._actions.find(x=>x.getClip().name==='%s'); if(!a) return false; a.reset().play(); a.time=Math.min(%f, a.getClip().duration*0.6); a.paused=true; h.mixer.update(0); return true;})()" % (clip, t)
POSES = [("rest", 0), ("idle", 1.3), ("walk", 0.56), ("aim", 2.06)]
PROBE = """(()=>{const r=__cc.valerie(), h=__cc.hook(); r.updateWorldMatrix(true,true);
  const b=new THREE_Box(); return null;})()"""
INFO = """(()=>{const r=__cc.valerie(), h=__cc.hook(); let tex=false, mesh=null; r.traverse(n=>{if(n.isSkinnedMesh){mesh=n; if(n.material&&n.material.map) tex=true;}});
  {const h_=__cc.hook(); if(h_) for(const a of h_.mixer._actions) a.stop();} const R_=__cc.valerie(); const P_=R_.position.clone(), Q_=R_.quaternion.clone(), S_=R_.scale.clone(); R_.position.set(0,0,0); R_.quaternion.identity(); R_.scale.set(1,1,1); R_.updateMatrixWorld(true); R_.traverse(n=>{if(n.isSkinnedMesh) n.skeleton.pose();}); R_.position.copy(P_); R_.quaternion.copy(Q_); R_.scale.copy(S_); R_.updateMatrixWorld(true); mesh.skeleton.update();
  const p=mesh.geometry.attributes.position; let lo=1e9, hi=-1e9; const v=mesh.position.clone(); 
  for(let i=0;i<p.count;i+=7){ v.fromBufferAttribute(p,i); mesh.applyBoneTransform? mesh.applyBoneTransform(i,v) : mesh.boneTransform(i,v); v.applyMatrix4(mesh.matrixWorld); lo=Math.min(lo,v.y); hi=Math.max(hi,v.y);}
  let rifle=null; r.traverse(o=>{ if(/rifle/i.test(o.name||'') && !rifle) rifle={name:o.name, parent:o.parent&&o.parent.name, vis:o.visible}; });
  return {luna:!!r.userData.lunaFile, route:r.userData.lunaRoute, fitH:r.userData.fitH, clips:h?h.clipNames:null, textured:tex, height:+(hi-lo).toFixed(3), rootScale:+R_.scale.y.toFixed(4), feetY:+lo.toFixed(3),
    label:(document.getElementById('hp-label')||{}).textContent, status:(document.getElementById('status')||{}).textContent, rifle};})()"""
RIFLE_POSE = """(()=>{let ok=false, fb=false; __cc.valerie().traverse(o=>{ if(o.name==='held_rifle' && o.visible) fb=true; }); __cc.valerie().traverse(o=>{ if(o.name==='prop_story_rifle' && o.visible && !fb){ let p=o.parent; while(p){ if(/RightHand$/.test(p.name)) ok=true; p=p.parent; } } }); return ok;})()"""
VIEWS = {"rest": ["front", "back", "side", "underarm", "ual_tight", "uar_tight", "hands", "crotch_tight"],
         "idle": ["front", "back", "side"], "walk": ["front", "back", "side"],
         "aim": ["front", "back", "side", "underarm", "ual_tight", "uar_tight", "hands", "crotch_tight"]}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for tag in ROUTES:
            ctx = await b.new_context(viewport={"width": 1000, "height": 760}); pg = await ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e, errs=errs: errs.append("page: " + str(e)))
            pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
            await pg.goto(BASE + "index.html?luna=" + tag)
            await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
            if tag in ADULT:
                on = await pg.evaluate("document.getElementById('btn-adult').textContent.endsWith('ON')")
                if not on:
                    await pg.click("#btn-adult"); await pg.wait_for_timeout(200); await pg.click("#adult-yes")
            await pg.wait_for_function("__cc.valerie().userData.lunaFile && __cc.hook()", timeout=120000)
            await pg.wait_for_timeout(1500)
            info = await pg.evaluate(INFO); print(tag, info, flush=True)
            chk(tag + "_loaded", info["luna"] and info["route"] == tag and info["label"] == "Pvt. Luna", info)
            chk(tag + "_clips", set(["idle", "walk", "run", "aim", "fire"]).issubset(set(info["clips"] or [])) and info["textured"], {"clips": info["clips"], "textured": info["textured"]})
            chk(tag + "_height", abs(info["height"] - info["fitH"]) < 0.03 and abs(info["feetY"]) < 0.05, {"h": info["height"], "target": info["fitH"], "feetY": info["feetY"]})
            rifle_ok = []
            for pose, t in POSES:
                await pg.evaluate(pose_js(pose, t)); await pg.wait_for_timeout(700)
                if pose != "rest": rifle_ok.append((pose, await pg.evaluate(RIFLE_POSE)))
                for view in VIEWS[pose]:
                    await pg.evaluate(f"{CAM_FN}('{view}')"); await pg.wait_for_timeout(250)
                    await pg.screenshot(path=str(O / f"{tag}_{pose}_{view}.png"))
            chk(tag + "_rifle_on_hand", all(x[1] for x in rifle_ok), rifle_ok)
            chk(tag + "_zero_console", not errs, errs)
            R["per_route"][tag] = {"info": info, "errors": errs}
            await ctx.close()
        # default flow (no ?luna=): Valerie loads, Luna button hidden, Deploy gives a tactics board, console clean
        ctx = await b.new_context(viewport={"width": 1000, "height": 760}); pg = await ctx.new_page(); errs = []; reqs = []
        pg.on("pageerror", lambda e: errs.append("page: " + str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("request", lambda r: reqs.append(r.url))
        await pg.goto(BASE + "index.html")
        await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000); await pg.wait_for_timeout(1200)
        d = await pg.evaluate("({label:document.getElementById('hp-label').textContent, luna:!!__cc.valerie().userData.lunaFile, btn:[...document.querySelectorAll('[data-char=luna]')].every(b=>b.hidden), mode:__cc.mode()})")
        chk("default_valerie_loads", d["label"].startswith("Capt. Valerie") and not d["luna"], d)
        chk("default_luna_button_hidden_no_route", d["btn"], d)
        await pg.click("#btn-deploy"); await pg.wait_for_timeout(2500)
        d2 = await pg.evaluate("({mode:__cc.mode(), tiles:__cc.moveTiles(), phase:__cc.phase()})")
        chk("default_deploy_tactics_tiles", d2["mode"] == "tactics" and d2["tiles"] > 0, d2)
        chk("default_no_luna_requests_zero_console", not errs and not any("luna" in u for u in reqs), {"errs": errs, "luna_reqs": [u for u in reqs if "luna" in u]})
        await ctx.close()
        # gate: ?luna=nude with 18+ OFF must not request or load the nude file
        ctx = await b.new_context(viewport={"width": 1000, "height": 760}); pg = await ctx.new_page(); reqs = []
        pg.on("request", lambda r: reqs.append(r.url))
        await pg.goto(BASE + "index.html?luna=nude"); await pg.wait_for_function("window.__cc && __cc.valerie()", timeout=120000); await pg.wait_for_timeout(2500)
        d3 = await pg.evaluate("({luna:!!__cc.valerie().userData.lunaFile, label:document.getElementById('hp-label').textContent, adult:document.getElementById('btn-adult').textContent})")
        chk("gate_nude_route_adult_off_not_loaded", not d3["luna"] and not any("luna_nude" in u for u in reqs), {"d": d3, "reqs": [u for u in reqs if "luna" in u]})
        await ctx.close()
        await b.close()
    R["n_pass"] = sum(c["ok"] for c in R["checks"]); R["n"] = len(R["checks"])
    (O / "luna_playtest.json").write_text(json.dumps(R, indent=2)); print("PLAYTEST", R["n_pass"], "/", R["n"])
asyncio.run(main())
