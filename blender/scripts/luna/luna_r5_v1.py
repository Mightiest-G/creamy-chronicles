# round 5: replace the body-side flank cap fill near the left shoulder with a smooth refill.
# env: BLEND OUTBLEND STATE SRCNPZ  [SIDE=Left CAPR=0.30 SUB=2 RELAX=40 SNAP=0|1 SNAPD=0.02 SNAPW=0.8 POSTR=6 UVMODE=src|uniform ARMCAPS=0|1 TAG]
import bpy, bmesh, os, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; STATE=os.environ.get('STATE','x'); TAG=os.environ.get('TAG',STATE)
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')
P='mixamorig:'; ROOT='/workspace/project2/cast300k'; t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
SIDE=os.environ.get('SIDE','Left'); CAPR=float(os.environ.get('CAPR','0.30')); SUB=int(os.environ.get('SUB','2')); RELAX=int(os.environ.get('RELAX','40'))
SNAP=os.environ.get('SNAP','1')=='1'; SNAPD=float(os.environ.get('SNAPD','0.02')); SNAPW=float(os.environ.get('SNAPW','0.8')); POSTR=int(os.environ.get('POSTR','6'))
UVMODE=os.environ.get('UVMODE','src'); ARMCAPS=os.environ.get('ARMCAPS','0')=='1'
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']
bpy.context.view_layer.objects.active=me; me.select_set(True)
if me.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
REP={'state':STATE,'tag':TAG}
src=np.load(os.environ['SRCNPZ']); SV=src['V']; ST=src['T']; SU=src['U']
bvh=BVHTree.FromPolygons([tuple(v) for v in SV.tolist()],[tuple(t) for t in ST.tolist()])
sn=np.cross(SV[ST[:,1]]-SV[ST[:,0]],SV[ST[:,2]]-SV[ST[:,0]]); sn/=np.maximum(np.linalg.norm(sn,axis=1,keepdims=True),1e-12)
head=Vector(arm.data.bones[P+SIDE+'Arm'].head_local)
bm=bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table()
capl=bm.faces.layers.int.get('capf'); dl=bm.verts.layers.deform.active; uvl=bm.loops.layers.uv.active
gnames={g.index:g.name for g in me.vertex_groups}; gidx={g.name:g.index for g in me.vertex_groups}
# components
seen=set(); comps=[]
for f in bm.faces:
    if f.index in seen: continue
    st=[f]; seen.add(f.index); c=[f]
    while st:
        x=st.pop()
        for e in x.edges:
            for g in e.link_faces:
                if g.index not in seen: seen.add(g.index); st.append(g); c.append(g)
    comps.append(c)
comps.sort(key=len,reverse=True); body=set(f.index for f in comps[0])
bcap=[f for f in bm.faces if f.index in body and f[capl]==1 and (f.calc_center_median()-head).length<CAPR]
acap=[f for f in bm.faces if f.index not in body and f[capl]==1 and (f.calc_center_median()-head).length<CAPR] if ARMCAPS else []
kill=bcap+acap
REP['deleted_body_cap_faces']=len(bcap); REP['deleted_arm_cap_faces']=len(acap)
# surface the cap meets: reference normal of ring faces
ringv=set(v for f in kill for v in f.verts)
kset=set(kill)
bmesh.ops.delete(bm,geom=kill,context='FACES')
ringv=[v for v in ringv if v.is_valid]; rset=set(ringv)
redges=list({e for v in ringv for e in v.link_edges if e.is_boundary and e.verts[0] in rset and e.verts[1] in rset})
res=bmesh.ops.holes_fill(bm,edges=redges,sides=max(64,len(redges)+2)); pf=res['faces']
log('holes_fill -> %d faces'%len(pf))
if not pf:
    res=bmesh.ops.triangle_fill(bm,edges=redges,use_beauty=True); pf=[g for g in res['geom'] if isinstance(g,bmesh.types.BMFace)]
    log('triangle_fill -> %d faces'%len(pf))
tri=bmesh.ops.triangulate(bm,faces=pf,quad_method='BEAUTY',ngon_method='BEAUTY'); pf=list(set(tri['faces'])|set(f for f in pf if f.is_valid and len(f.verts)==3))
log('deleted %d body + %d arm cap faces; ring verts %d, ring edges %d, patch tris %d'%(len(bcap),len(acap),len(ringv),len(redges),len(pf)))
# orient patches like their neighbours
def patches(faces):
    fs=set(faces); out=[]; done=set()
    for f0 in faces:
        if f0 in done: continue
        c=[f0]; done.add(f0); st=[f0]
        while st:
            x=st.pop()
            for e in x.edges:
                for g in e.link_faces:
                    if g in fs and g not in done: done.add(g); st.append(g); c.append(g)
        out.append(c)
    return out
bm.normal_update()
for comp in patches(pf):
    cs=set(comp); vote=0
    for f in comp:
        for e in f.edges:
            for g in e.link_faces:
                if g not in cs: vote+= 1 if f.normal.dot(g.normal)>0 else -1
    if vote<0: bmesh.ops.reverse_faces(bm,faces=comp)
bm.normal_update()
pset=set(pf)
for r_ in range(SUB):
    ie=list({e for f in pset if f.is_valid for e in f.edges if all(g in pset for g in e.link_faces) and len(e.link_faces)==2})
    sr=bmesh.ops.subdivide_edges(bm,edges=ie,cuts=1,use_grid_fill=True,use_single_edge=False)
    nf=[g for g in sr['geom_inner'] if isinstance(g,bmesh.types.BMFace)]+[g for g in sr['geom_split'] if isinstance(g,bmesh.types.BMFace)]
    pset=set(f for f in pset if f.is_valid)|set(nf)
    pset=set(f for f in pset if f.is_valid)
tr=bmesh.ops.triangulate(bm,faces=list(pset)); pset=set(tr['faces'])|set(f for f in pset if f.is_valid)
pset=set(f for f in pset if f.is_valid)
pf=list(pset)
for f in pf: f[capl]=1; f.smooth=True
pverts=set(v for f in pf for v in f.verts); pset=set(pf)
ringv=[v for v in pverts if any(f not in pset for f in v.link_faces)]; rset=set(ringv); inner=[v for v in pverts if v not in rset]
log('dbg ring valid %d, ring in pverts %d, pverts valid %d'%(sum(1 for v in rset if v.is_valid),len(rset&pverts),sum(1 for v in pverts if v.is_valid)))
bm.normal_update()
log('patch: %d tris, %d verts (%d interior)'%(len(pf),len(pverts),len(inner)))
# relax
def lap(verts,it,fac):
    for _ in range(it):
        newp={}
        for v in verts:
            nb=[e.other_vert(v) for e in v.link_edges]
            if nb: newp[v]=v.co.lerp(sum((n.co for n in nb),Vector())/len(nb),fac)
        for v,p in newp.items(): v.co=p
lap(inner,RELAX,0.6)
bm.normal_update()
snapstat=None
if SNAP:
    # outward reference: average normal of the non-patch faces around the ring
    n_ref=Vector()
    for v in ringv:
        for f in v.link_faces:
            if f not in pset: n_ref+=f.normal
    n_ref.normalize()
    moved=[]; 
    for v in inner:
        n=v.normal.copy()
        if n.dot(n_ref)<0: n=-n
        loc,nrm,fi,d=bvh.find_nearest(v.co,SNAPD)
        if fi is None: continue
        if Vector(sn[fi]).dot(n)<0.5: continue
        v.co=v.co.lerp(loc,SNAPW); moved.append(d)
    snapstat=dict(snapped=len(moved),of=len(inner),mean_mm=round(float(np.mean(moved))*1000,2) if moved else 0,max_mm=round(float(np.max(moved))*1000,2) if moved else 0)
    lap(inner,POSTR,0.3)
REP['snap']=snapstat; log('snap %s'%snapstat)
# weights: torso-only, IDW from ring verts
armg=set(gidx[n] for n in gidx if any(n.endswith(s+b) for s in ('Left','Right') for b in ('Arm','ForeArm','Hand')))
rv=list(ringv); rco=np.array([v.co[:] for v in rv]); 
rw=[]
for v in rv:
    w={g:x for g,x in v[dl].items() if g not in armg}; s=sum(w.values()); rw.append({g:x/s for g,x in w.items()} if s>1e-6 else {})
from scipy.spatial import cKDTree
kt=cKDTree(rco)
for v in inner:
    d,ix=kt.query(np.array(v.co[:]),k=min(8,len(rv))); d=np.atleast_1d(d); ix=np.atleast_1d(ix); acc={}
    for dd,i in zip(d,ix):
        ww=1.0/max(dd,1e-3)**2
        for g,x in rw[i].items(): acc[g]=acc.get(g,0)+ww*x
    if not acc: continue
    top=sorted(acc.items(),key=lambda kv:-kv[1])[:4]; s=sum(x for _,x in top)
    for g in list(v[dl].keys()): del v[dl][g]
    for g,x in top: v[dl][g]=x/s
# UV
img=next((im for im in bpy.data.images if 'basecolor' in im.name.lower() and 'rifle' not in im.name.lower() and im.size[0]>0),None)
bw,bh=img.size; px=np.empty(bw*bh*4,np.float32); img.pixels.foreach_get(px); px=px.reshape(bh,bw,4)[:,:,:3]*255
col=lambda uv: px[int((uv[1]%1.0)*(bh-1)),int((uv[0]%1.0)*(bw-1))]
ring_uvs=[]
for v in rv:
    for l in v.link_loops:
        if l.face not in pset: ring_uvs.append(l[uvl].uv.copy())
rc=np.array([col(u) for u in ring_uvs]); rmed=np.median(rc,axis=0)
okuv=[u for u,c in zip(ring_uvs,rc) if np.abs(c-rmed).sum()<45] or ring_uvs
best=min(okuv,key=lambda u:np.abs(col(u)-rmed).sum())
nsrc=nfb=0
for f in pf:
    done=False
    if UVMODE=='src':
        c=f.calc_center_median(); loc,nrm,fi,d=bvh.find_nearest(c)
        if fi is not None and d<0.04:
            a,b,c3=[Vector(SV[i]) for i in ST[fi]]; ua,ub,uc=[Vector((SU[fi][k][0],SU[fi][k][1],0)) for k in range(3)]
            uvs=[barycentric_transform(l.vert.co,a,b,c3,ua,ub,uc) for l in f.loops]
            cs=[col((u.x,u.y)) for u in uvs]
            if all(np.abs(x-rmed).sum()<90 for x in cs):
                for l,u in zip(f.loops,uvs): l[uvl].uv=(u.x,u.y)
                done=True; nsrc+=1
    if not done:
        for l in f.loops: l[uvl].uv=best
        nfb+=1
REP['uv']=dict(mode=UVMODE,from_source=nsrc,uniform=nfb,ring_median=[round(float(x)) for x in rmed])
log('uv %s'%REP['uv'])
bm.to_mesh(me.data); bm.free()
me.data.update()
# corrective normals (smooth cap interior, shared across the cut)
nv=len(me.data.vertices); vn=np.array([v.normal[:] for v in me.data.vertices]); co=np.array([v.co[:] for v in me.data.vertices])
kd=cKDTree(co); pairs=kd.query_pairs(1e-5,output_type='ndarray')
ev=np.array([e.vertices[:] for e in me.data.edges])
import scipy.sparse as sp
Aj=sp.coo_matrix((np.ones(len(ev)*2),(np.r_[ev[:,0],ev[:,1]],np.r_[ev[:,1],ev[:,0]])),shape=(nv,nv)).tocsr(); deg=np.maximum(np.asarray(Aj.sum(1)).ravel(),1)
if len(pairs):
    s_=vn.copy(); np.add.at(s_,pairs[:,0],vn[pairs[:,1]]); np.add.at(s_,pairs[:,1],vn[pairs[:,0]]); vn=s_
cf=me.data.attributes['capf'].data; noncap=np.zeros(nv,bool); capv=np.zeros(nv,bool)
for pl in me.data.polygons:
    (capv if cf[pl.index].value==1 else noncap)[list(pl.vertices)]=True
cin=capv&~noncap; near=np.linalg.norm(co-np.array(head[:]),axis=1)<CAPR; cn=cin&near
vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-9)
for _ in range(40):
    nb=(Aj@vn)/deg[:,None]; vn=np.where(cn[:,None],nb,vn); vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-9)
me.data.normals_split_custom_set_from_vertices([tuple(x) for x in vn])
# boundary / nonmanifold of the result
bm2=bmesh.new(); bm2.from_mesh(me.data); REP['boundary_edges']=sum(1 for e in bm2.edges if e.is_boundary); REP['nonmanifold_edges']=sum(1 for e in bm2.edges if len(e.link_faces)>2); bm2.free()
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
arm.animation_data.action=None
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/r5_%s.json'%TAG,'w'),indent=1); print('R5',json.dumps(REP),flush=True)
