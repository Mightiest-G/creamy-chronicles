#!/usr/bin/env python3
"""In-game Luna shots (no playtest asserts): UI hidden, character moved/rotated to the fixed orbit camera, zoom for tight views.
env ROUTES=intact,damaged,underwear,nude POSES=rest,idle,walk,aim VIEWS=... OUT=dir  (server on 8091)"""
import asyncio, os
from pathlib import Path
from playwright.async_api import async_playwright
O = Path(os.environ.get("OUT", "/workspace/project2/cast300k/luna/preview/ingame")); O.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:8091/"
ROUTES = os.environ.get("ROUTES", "intact,damaged,underwear,nude").split(",")
POSES = os.environ.get("POSES", "rest,idle,walk,aim").split(",")
ADULT = {"underwear", "nude"}
# name: [zoom, yaw offset rad, poi]
VIEWS = {"front": [2.3, 0, "center"], "back": [2.3, 3.14159, "center"], "side": [2.3, 1.5708, "center"],
         "underarm": [2.6, 0.0, "chest"], "ual_tight": [4.0, -0.9, "armpitL"], "uar_tight": [4.0, 0.9, "armpitR"],
         "hands": [3.2, 0.0, "hands"], "crotch_tight": [3.5, 0.0, "crotch"]}
SEL = os.environ.get("VIEWS"); 
if SEL: VIEWS = {k: v for k, v in VIEWS.items() if k in SEL.split(",")}
SETUP = r'''(()=>{ for (const id of ['top','hud','log','pct','overlay']) { const e=document.getElementById(id); if(e) e.style.display='none'; }
  const cam=__cc.camera(); const d=cam.getWorldDirection(cam.position.clone()); window.__d=[d.x,d.y,d.z];
  return true; })()'''
VIEW_JS = r'''((spec)=>{
  const [zoom,yawOff,poi]=spec; const R=__cc.valerie(), cam=__cc.camera();
  const B={}; R.traverse(n=>{ if(n.isBone) B[n.name.replace('mixamorig','').replace(':','')]=n; });
  const w=n=>{ const e=B[n].matrixWorld.elements; return [e[12],e[13],e[14]]; };
  const avg=(...p)=>[0,1,2].map(i=>p.reduce((s,q)=>s+q[i],0)/p.length);
  const dir=new cam.position.constructor(); cam.getWorldDirection(dir);
  const C=[cam.position.x,cam.position.y,cam.position.z], d=[dir.x,dir.y,dir.z];
  R.updateMatrixWorld(true);
  const toe=avg(w('LeftToeBase'),w('RightToeBase')), foot=avg(w('LeftFoot'),w('RightFoot'));
  let fx=toe[0]-foot[0], fz=toe[2]-foot[2]; const cur=Math.atan2(fx,fz);
  const hl=Math.hypot(d[0],d[2])||1; const want=Math.atan2(-d[0]/hl,-d[2]/hl)+yawOff;
  R.rotation.y += want-cur; R.updateMatrixWorld(true);
  const hips=w('Hips');
  if(window.__L==null) window.__L=(hips[0]-C[0])*d[0]+(hips[1]-C[1])*d[1]+(hips[2]-C[2])*d[2];
  let P;
  if(poi==='center') P=[hips[0],hips[1]+0.15,hips[2]];
  else if(poi==='chest') { const a=w('Spine2'); P=[a[0],a[1]-0.05,a[2]]; }
  else if(poi==='armpitL') { const a=w('LeftArm'); P=[a[0],a[1]-0.07,a[2]]; }
  else if(poi==='armpitR') { const a=w('RightArm'); P=[a[0],a[1]-0.07,a[2]]; }
  else if(poi==='hands') P=avg(w('LeftHand'),w('RightHand'));
  else if(poi==='crotch') P=[hips[0],hips[1]-0.16,hips[2]];
  const L=window.__L; const T=[C[0]+d[0]*L, C[1]+d[1]*L, C[2]+d[2]*L];
  R.position.x+=T[0]-P[0]; R.position.y+=T[1]-P[1]; R.position.z+=T[2]-P[2];
  R.updateMatrixWorld(true); cam.zoom=zoom; cam.updateProjectionMatrix(); return {cur,want};
})'''
def pose_js(clip, t):
    if clip == "rest":
        return "(()=>{const h=__cc.hook(); if(h) for(const a of h.mixer._actions) a.stop(); const R_=__cc.valerie(); const P_=R_.position.clone(), Q_=R_.quaternion.clone(), S_=R_.scale.clone(); R_.position.set(0,0,0); R_.quaternion.identity(); R_.scale.set(1,1,1); R_.updateMatrixWorld(true); R_.traverse(n=>{if(n.isSkinnedMesh) n.skeleton.pose();}); R_.position.copy(P_); R_.quaternion.copy(Q_); R_.scale.copy(S_); R_.updateMatrixWorld(true); return true;})()"
    return "(()=>{const h=__cc.hook(); if(!h) return false; for(const a of h.mixer._actions) a.stop(); const a=h.mixer._actions.find(x=>x.getClip().name==='%s'); if(!a) return false; a.reset().play(); a.time=Math.min(%f, a.getClip().duration*0.6); a.paused=true; h.mixer.update(0); return true;})()" % (clip, t)
PT = {"rest": 0, "idle": 1.3, "walk": 0.56, "aim": 2.06}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for tag in ROUTES:
            ctx = await b.new_context(viewport={"width": 900, "height": 900}); pg = await ctx.new_page(); errs = []
            pg.on("pageerror", lambda e, errs=errs: errs.append(str(e))); pg.on("console", lambda m, errs=errs: errs.append(m.text) if m.type == "error" else None)
            await pg.goto(BASE + "index.html?luna=" + tag)
            await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
            if tag in ADULT:
                if not await pg.evaluate("document.getElementById('btn-adult').textContent.endsWith('ON')"):
                    await pg.click("#btn-adult"); await pg.wait_for_timeout(200); await pg.click("#adult-yes")
            await pg.wait_for_function("__cc.valerie().userData.lunaFile && __cc.hook()", timeout=120000)
            await pg.wait_for_timeout(1500); await pg.evaluate(SETUP)
            for pose in POSES:
                await pg.evaluate(pose_js(pose, PT[pose])); await pg.evaluate("(()=>{__cc.valerie().traverse(o=>{ if(/rifle/i.test(o.name||'') && o.isObject3D && !o.isBone) o.visible=%s; });})()" % ("false" if pose=="rest" else "true")); await pg.wait_for_timeout(500)
                for name, spec in VIEWS.items():
                    await pg.evaluate(VIEW_JS + "(" + str(spec).replace("'", '"') + ")"); await pg.wait_for_timeout(300)
                    await pg.screenshot(path=str(O / f"{tag}_{pose}_{name}.png"))
            print(tag, "done, console errors:", errs, flush=True)
            await ctx.close()
        await b.close()
asyncio.run(main())
