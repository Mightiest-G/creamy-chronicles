# r5b: reshape the LEFT body-side flank cap (the 'torn strip' in aim) onto the 300k source surface.
# env: BLEND OUTBLEND STATE SRCNPZ TAG [MODE=ray|near] [IT=12] [W=0.7] [UV=skin|keep] [ARMCAP=0]
import bpy, bmesh, os, json, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; STATE=os.environ.get('STATE','x'); TAG=os.environ.get('TAG',STATE)
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')
P='mixamorig:'; ROOT='/workspace/project2/cast300k'; t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
MODE=os.environ.get('MODE','ray'); IT=int(os.environ.get('IT','12')); W=float(os.environ.get('W','0.7')); UV=os.environ.get('UV','skin'); MAXD=float(os.environ.get('MAXD','0.05'))
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']
bpy.context.view_layer.objects.active=me; me.select_set(True)
if me.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
src=np.load(os.environ['SRCNPZ']); SV=src['V']; ST=src['T']; SU=src['U']
bvh=BVHTree.FromPolygons([tuple(v) for v in SV.tolist()],[tuple(t) for t in ST.tolist()])
head=arm.data.bones[P+'LeftArm'].head_local
bm=bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
capl=bm.faces.layers.int.get('capf'); uvl=bm.loops.layers.uv.active; dl=bm.verts.layers.deform.active
seen=set(); comps=[]
for f in bm.faces:
    if f.index in seen: continue
    s=[f]; seen.add(f.index); c=[f]
    while s:
        x=s.pop()
        for e in x.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); s.append(g); c.append(g)
    comps.append(c)
comps.sort(key=len,reverse=True); body=set(f.index for f in comps[0])
caps=[f for f in bm.faces if f.index in body and f[capl]==1 and (f.calc_center_median()-head).length<0.30 and f.calc_center_median().x>0.05]
cset=set(caps); cv=set(v for f in caps for v in f.verts)
ring=set(v for v in cv if any(f not in cset for f in v.link_faces)); inner=[v for v in cv if v not in ring]
bm.normal_update()
REP={'state':STATE,'tag':TAG,'cap_faces':len(caps),'inner':len(inner),'ring':len(ring)}
def src_dist(v):
    r=bvh.find_nearest(v.co); return r[3] if r[3] is not None else 0
before=[src_dist(v) for v in inner]
moved=0
for it in range(IT):
    newp={}
    for v in inner:
        n=v.normal.copy()
        tgt=None
        if MODE=='ray':
            best=None
            for sgn in (1,-1):
                loc,nrm,fi,d=bvh.ray_cast(v.co+n*sgn*0.0005,n*sgn,MAXD)
                if loc is not None and (best is None or d<best[1]): best=(loc,d)
            if best is not None: tgt=best[0]
        if tgt is None:
            loc,nrm,fi,d=bvh.find_nearest(v.co,MAXD)
            if loc is not None: tgt=loc
        nb=[e.other_vert(v).co for e in v.link_edges]; avg=sum(nb,Vector())/len(nb)
        p=v.co.lerp(tgt,W) if tgt is not None else v.co.copy()
        newp[v]=p.lerp(avg,0.25)
        if tgt is not None: moved+=1
    for v,p in newp.items(): v.co=p
bm.normal_update()
after=[src_dist(v) for v in inner]
REP['src_dist_mm']=dict(before=[round(float(np.median(before))*1000,1),round(float(np.max(before))*1000,1)],after=[round(float(np.median(after))*1000,1),round(float(np.max(after))*1000,1)])
log('src dist %s'%REP['src_dist_mm'])
# UV: per-face source projection where the projected triangle is compact; otherwise nearest skin-coloured ring loop UV
img=next((im for im in bpy.data.images if 'basecolor' in im.name.lower() and 'rifle' not in im.name.lower() and im.size[0]>0),None)
bw,bh=img.size; px=np.empty(bw*bh*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(bh,bw,4)[:,:,:3]*255
col=lambda u: px[int((u[1]%1.0)*(bh-1)),int((u[0]%1.0)*(bw-1))]
from mathutils.geometry import barycentric_transform
ringuv=[]
for v in ring:
    for l in v.link_loops:
        if l.face not in cset: ringuv.append((v,l[uvl].uv.copy()))
skin=[(v,u) for v,u in ringuv if (lambda c: c[0]>120 and c[0]-c[2]>45)(col(u))] or ringuv
rc=np.array([col(u) for v,u in skin]); med=np.median(rc,axis=0)
bu=skin[int(np.argmin(np.abs(rc-med).sum(1)))][1]
from scipy.spatial import cKDTree
skd=cKDTree(np.array([v.co[:] for v,u in skin]))
nsrc=nun=0
if UV!='keep':
    for f in caps:
        done=False
        if UV in ('src','skin'):
            c=f.calc_center_median(); loc,nrm,fi,d=bvh.find_nearest(c)
            if fi is not None and d<0.03:
                a,b_,c3=[Vector(SV[i]) for i in ST[fi]]; ua,ub,uc=[Vector((SU[fi][k][0],SU[fi][k][1],0)) for k in range(3)]
                uvs=[barycentric_transform(l.vert.co,a,b_,c3,ua,ub,uc) for l in f.loops]
                cs=[col((u.x,u.y)) for u in uvs]
                ext=max(max(u.x for u in uvs)-min(u.x for u in uvs),max(u.y for u in uvs)-min(u.y for u in uvs))
                if ext<0.02 and all((x[0]>120 and x[0]-x[2]>40) for x in cs):
                    for l,u in zip(f.loops,uvs): l[uvl].uv=(u.x,u.y)
                    done=True; nsrc+=1
        if not done:
            if UV=='uniform': u=bu
            else:
                dd,ii=skd.query(np.array(f.calc_center_median()[:])); u=skin[int(ii)][1]
            for l in f.loops: l[uvl].uv=u
            nun+=1
REP['uv']=dict(mode=UV,from_source=nsrc,skin_sample=nun,skin_ring=len(skin),median=[round(float(x)) for x in med])
log('uv %s'%REP['uv'])
bm.to_mesh(me.data); bm.free(); me.data.update()
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
arm.animation_data.action=None
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/r5b_%s.json'%TAG,'w'),indent=1); print('R5B',json.dumps(REP),flush=True)
