#!/usr/bin/env python3
"""G5 in-game tight shots. OrbitControls clamps camera distance (>=2.2 m) and always looks at its target, so we
place the camera ~3 m away along the wanted direction and then zoom with camera.setViewOffset() onto the projected
spot (renders that sub-rectangle at full resolution). Read-only: no app/route changes."""
import asyncio, os, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
O=Path(os.environ.get('OUTDIR','/workspace/project2/maya_repair/work/g6/preview/ingame')); O.mkdir(parents=True,exist_ok=True)
BASE="http://127.0.0.1:8080/"
ROUTES=[r.split('=') for r in os.environ.get('ROUTES','m12=m12,g4=g4').split(',')]
SHOTS=[s.split(':') for s in os.environ.get('SHOTS','aim:uar_front,aim:uar_back,idle:flank,idle:ual,aim:chestR,idle:chestR_idle').split(',')]
NOSH=os.environ.get('NOSHADOW')=='1'; Z=float(os.environ.get('ZOOM','3.5'))
JS=r'''(([spot,zoom])=>{
  const t=__cc.valerie(), cam=__cc.camera(); const B={};
  t.traverse(n=>{ if(n.name && n.name.startsWith('mixamorig')) B[n.name.slice(9)]=n; });
  const w=n=>{const e=B[n].matrixWorld.elements; return [e[12],e[13],e[14]];};
  const l=w('LeftShoulder'), r=w('RightShoulder');
  let ux=r[0]-l[0], uz=r[2]-l[2]; const ul=Math.hypot(ux,uz)||1; ux/=ul; uz/=ul; const fx=uz, fz=-ux;
  const lerp=(a,b,k)=>[a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,a[2]+(b[2]-a[2])*k];
  const add=(a,s,dx,dy,dz)=>[a[0]+dx*s,a[1]+dy*s,a[2]+dz*s];
  let p, d;  // spot, camera dir (f,u,up)
  if(spot==='full'){ p=lerp(w('Hips'),w('Spine2'),0.6); d=[1,0.25,0.1]; }
  if(spot==='uar_front'){ p=lerp(w('RightArm'),w('RightShoulder'),0.3); p[1]-=0.06; d=[1,0.8,0.3]; }
  else if(spot==='uar_back'){ p=lerp(w('RightArm'),w('RightShoulder'),0.3); p[1]-=0.04; d=[-1,0.8,0.3]; }
  else if(spot==='flank'){ p=lerp(w('Spine'),w('RightUpLeg'),0.5); p=add(p,0.13,ux,0,uz); d=[1,0.5,0.15]; }
  else if(spot==='ual'){ p=w('LeftArm'); p[1]-=0.07; d=[0.6,-1,0.2]; }
  else if(spot==='ual_side'){ p=w('LeftArm'); p[1]-=0.07; d=[-0.1,-1,0.15]; }
  else if(spot==='chestR'){ p=lerp(w('RightArm'),w('Spine2'),0.45); d=[1,-0.35,0.15]; }
  else if(spot==='chestL'){ p=lerp(w('LeftArm'),w('Spine2'),0.45); d=[1,0.35,0.15]; }
  else if(spot==='chestR_idle'){ p=lerp(w('RightArm'),w('Spine2'),0.45); d=[1,0.6,0.15]; }
  else if(spot==='crotch'){ p=w('Hips'); p[1]-=0.09; p=add(p,0.06,fx,0,fz); d=[1,0,0.05]; }
  let dx=d[0]*fx+d[1]*ux, dz=d[0]*fz+d[1]*uz, dy=d[2]; const dl=Math.hypot(dx,dy,dz); dx/=dl; dy/=dl; dz/=dl;
  cam.clearViewOffset();
  cam.position.set(p[0]+dx*3.0, p[1]+dy*3.0, p[2]+dz*3.0);
  window.__g5spot=p; window.__g5zoom=zoom; return {p,cam:cam.position.toArray()};
})'''
ZOOMJS=r'''(()=>{
  const cam=__cc.camera(); const p=window.__g5spot, z=window.__g5zoom;
  const v=cam.position.clone().set(p[0],p[1],p[2]).project(cam);
  const W=window.innerWidth, H=window.innerHeight; const cx=(v.x+1)/2*W, cy=(1-v.y)/2*H;
  const w=W/z, h=H/z; cam.setViewOffset(W,H,cx-w/2,cy-h/2,w,h); cam.updateProjectionMatrix();
  return {ndc:[v.x,v.y,v.z],cx,cy};
})()'''
NOSHJS=r'''(()=>{ let root=__cc.valerie(); while(root.parent) root=root.parent; let n=0;
  root.traverse(o=>{ if(o.isLight && o.castShadow){ o.castShadow=false; n++; } }); return n; })()'''
SIDEJS=r'''(()=>{ const r=__cc.valerie(); const s=[]; r.traverse(n=>{ if(n.isMesh && n.visible){ const m=Array.isArray(n.material)?n.material:[n.material]; m.forEach(x=>s.push([n.name,x.name,x.side])); }}); return s; })()'''
POSE=r'''((name)=>{const h=__cc.hook(); for(const a of h.mixer._actions) a.stop(); const a=h.mixer._actions.find(x=>x.getClip().name===name); a.reset().play(); a.time=Math.min({idle:1.3,walk:0.56,aim:2.06}[name], a.getClip().duration*({idle:0.45,walk:0.42,aim:0.66}[name])); a.paused=true; h.mixer.update(0); return true;})'''
async def main():
    res={}
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        for tag,route in ROUTES:
            ctx=await b.new_context(viewport={"width":1280,"height":800}); pg=await ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto(BASE+("index.html" if route=="live" else "index.html?maya="+route))
            await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
            if not await pg.evaluate("document.getElementById('btn-adult').textContent.endsWith('ON')"):
                await pg.click("#btn-adult"); await pg.wait_for_timeout(200); await pg.click("#adult-yes")
            if route=="live":
                await pg.wait_for_selector('[data-char="maya"]', state="visible", timeout=30000)
                await pg.click('[data-char="maya"]')
            await pg.wait_for_function("__cc.valerie().userData && __cc.valerie().userData.mayaFile", timeout=120000)
            await pg.wait_for_timeout(500)
            await pg.evaluate("(()=>{const c=document.querySelector('canvas'); document.querySelectorAll('body *').forEach(el=>{ if(el!==c && !el.contains(c)) el.style.visibility='hidden'; });})()")
            sides=await pg.evaluate(SIDEJS)
            if NOSH: print(tag,'shadow lights off',await pg.evaluate(NOSHJS))
            if os.environ.get('NOTEX')=='1': print(tag,'notex',await pg.evaluate("(()=>{let k=0; __cc.valerie().traverse(n=>{ if(n.isMesh&&n.name==='char_maya'){ const ms=Array.isArray(n.material)?n.material:[n.material]; ms.forEach(m=>{ m.map=null; m.color&&m.color.setRGB(0.8,0.8,0.8); m.needsUpdate=true; k++; }); } }); return k;})()"))
            if os.environ.get('NORMVIS')=='1': print(tag,'normvis',await pg.evaluate("(()=>{let k=0; __cc.valerie().traverse(n=>{ if(n.isMesh&&n.name==='char_maya'){ n.material=new n.material.constructor({color:0xcccccc, side:2}); k++; } }); return k;})()"))
            res[tag]={'material_sides':sides,'shots':{}}
            for pose,spot in SHOTS:
                await pg.evaluate(f"{POSE}('{pose}')"); await pg.wait_for_timeout(int(os.environ.get('PWAIT','600')))
                info=await pg.evaluate(f"{JS}(['{spot}',{Z}])"); await pg.wait_for_timeout(400)
                zi=await pg.evaluate(ZOOMJS); await pg.wait_for_timeout(500)
                fn=O/f"{tag}_{pose}_{spot}{'_ns' if NOSH else ''}{'_notex' if os.environ.get('NOTEX')=='1' else ''}.png"; await pg.screenshot(path=str(fn))
                await pg.evaluate("__cc.camera().clearViewOffset()")
                res[tag]['shots'][f'{pose}_{spot}']={'spot':info,'zoom':zi}
                print('shot',fn.name,zi,flush=True)
            res[tag]['page_errors']=errs; await ctx.close()
        await b.close()
    (O/f"tight{'_ns' if NOSH else ''}.json").write_text(json.dumps(res,indent=1)); print('TIGHT_DONE',json.dumps({k:v['material_sides'] for k,v in res.items()}))
asyncio.run(main())
