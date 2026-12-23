#!/usr/bin/env python3
"""Pick the triangles under given screen pixels in an in-game tight shot (skinned positions, ray/triangle test).
Reports rest positions, skin weights and whether the hit is a back face. Read-only."""
import asyncio, os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from playwright.async_api import async_playwright
import importlib.util
spec=importlib.util.spec_from_file_location('t',os.path.join(os.path.dirname(__file__),'g5_tight.py'))
src=open(spec.origin).read().split('async def main')[0]
exec(src)
PIX=[tuple(map(float,p.split('/'))) for p in os.environ['PIX'].split(',')]
PICK=r'''((pix)=>{
  const r=__cc.valerie(), cam=__cc.camera(); let mesh=null; r.traverse(n=>{ if(n.isSkinnedMesh && n.name==='char_maya') mesh=n; });
  const g=mesh.geometry, pos=g.attributes.position, idx=g.index, N=pos.count;
  const P=new Float32Array(N*3); const v=cam.position.clone();
  for(let i=0;i<N;i++){ mesh.getVertexPosition(i,v); v.applyMatrix4(mesh.matrixWorld); P[3*i]=v.x;P[3*i+1]=v.y;P[3*i+2]=v.z; }
  const out=[];
  for(const [px,py] of pix){
    const W=window.innerWidth,H=window.innerHeight;
    const o=cam.position.clone(); const t=cam.position.clone().set(px/W*2-1, -(py/H*2-1), 0.5).unproject(cam); const d=t.sub(o).normalize();
    let best=null;
    for(let f=0;f<idx.count;f+=3){
      const a=idx.getX(f),b=idx.getX(f+1),c=idx.getX(f+2);
      const e1=[P[3*b]-P[3*a],P[3*b+1]-P[3*a+1],P[3*b+2]-P[3*a+2]], e2=[P[3*c]-P[3*a],P[3*c+1]-P[3*a+1],P[3*c+2]-P[3*a+2]];
      const p=[d.y*e2[2]-d.z*e2[1], d.z*e2[0]-d.x*e2[2], d.x*e2[1]-d.y*e2[0]]; const det=e1[0]*p[0]+e1[1]*p[1]+e1[2]*p[2];
      if(Math.abs(det)<1e-12) continue; const inv=1/det; const s=[o.x-P[3*a],o.y-P[3*a+1],o.z-P[3*a+2]];
      const u=(s[0]*p[0]+s[1]*p[1]+s[2]*p[2])*inv; if(u<0||u>1) continue;
      const q=[s[1]*e1[2]-s[2]*e1[1], s[2]*e1[0]-s[0]*e1[2], s[0]*e1[1]-s[1]*e1[0]]; const vv=(d.x*q[0]+d.y*q[1]+d.z*q[2])*inv; if(vv<0||u+vv>1) continue;
      const tt=(e2[0]*q[0]+e2[1]*q[1]+e2[2]*q[2])*inv; if(tt<=0) continue;
      if(!best||tt<best.t) best={t:tt,f:f/3,verts:[a,b,c],back:det<0};
    }
    if(best){ best.rest=best.verts.map(i=>[pos.getX(i),pos.getY(i),pos.getZ(i)].map(x=>+x.toFixed(4)));
      const si=g.attributes.skinIndex, sw=g.attributes.skinWeight; const bones=mesh.skeleton.bones;
      best.skin=best.verts.map(i=>[0,1,2,3].map(k=>[bones[si.getComponent(i,k)].name.replace('mixamorig',''),+sw.getComponent(i,k).toFixed(2)]).filter(x=>x[1]>0.01)); }
    out.push({px,py,hit:best});
  }
  return out;})'''
async def main2():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--use-gl=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
        tag,route=ROUTES[0]; pose,spot=SHOTS[0]
        ctx=await b.new_context(viewport={"width":1280,"height":800}); pg=await ctx.new_page()
        await pg.goto(BASE+"index.html?maya="+route)
        await pg.wait_for_function("window.__cc && __cc.valerie() && __cc.hook()", timeout=120000)
        if not await pg.evaluate("document.getElementById('btn-adult').textContent.endsWith('ON')"):
            await pg.click("#btn-adult"); await pg.wait_for_timeout(200); await pg.click("#adult-yes")
        await pg.wait_for_function("__cc.valerie().userData && __cc.valerie().userData.mayaFile", timeout=120000)
        await pg.wait_for_timeout(500)
        await pg.evaluate("(()=>{const c=document.querySelector('canvas'); document.querySelectorAll('body *').forEach(el=>{ if(el!==c && !el.contains(c)) el.style.visibility='hidden'; });})()")
        await pg.evaluate(f"{POSE}('{pose}')"); await pg.wait_for_timeout(600)
        await pg.evaluate(f"{JS}(['{spot}',{Z}])"); await pg.wait_for_timeout(400)
        await pg.evaluate(ZOOMJS); await pg.wait_for_timeout(500)
        await pg.screenshot(path=str(O/f"pick_{tag}_{pose}_{spot}.png"))
        res=await pg.evaluate(f"{PICK}({json.dumps(PIX)})")
        for r in res: print('PICK',json.dumps(r))
        await b.close()
asyncio.run(main2())
