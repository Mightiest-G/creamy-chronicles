# r5c: aim/fire corrective shape key for the left flank/armpit: in the posed aim frame, relax the body-side flank cap
# (+optional neighbours) and pull it toward the source surface mapped through the local torso transform; convert the
# posed correction back to rest space through the inverse blended skin matrix; key it 1 on aim/fire, 0 elsewhere.
# env: BLEND OUTBLEND STATE TAG [REGION=cap|capnb] [IT=30] [SRCW=0.3] [SRCNPZ] [SIDE=Left]
import bpy, bmesh, os, json, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BLEND=os.environ['BLEND']; OUT=os.environ['OUTBLEND']; STATE=os.environ.get('STATE','x'); TAG=os.environ.get('TAG',STATE)
assert os.path.realpath(OUT).startswith('/workspace/project2/cast300k/')
P='mixamorig:'; ROOT='/workspace/project2/cast300k'; t0=time.time()
def log(m): print('[%5.1fs] %s'%(time.time()-t0,m),flush=True)
SIDE=os.environ.get('SIDE','Left'); REGION=os.environ.get('REGION','cap'); IT=int(os.environ.get('IT','30')); SRCW=float(os.environ.get('SRCW','0.3'))
bpy.ops.wm.open_mainfile(filepath=BLEND)
me=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('char_')][0]; arm=bpy.data.objects['Armature']
scn=bpy.context.scene
src=np.load(os.environ['SRCNPZ']); SV=src['V']; ST=src['T']
bvh=BVHTree.FromPolygons([tuple(v) for v in SV.tolist()],[tuple(t) for t in ST.tolist()])
head=arm.data.bones[P+SIDE+'Arm'].head_local
bm=bmesh.new(); bm.from_mesh(me.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
capl=bm.faces.layers.int.get('capf')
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
sx=1 if SIDE=='Left' else -1
caps=[f for f in bm.faces if f.index in body and f[capl]==1 and (f.calc_center_median()-head).length<0.30 and f.calc_center_median().x*sx>0.05]
cset=set(caps); cv=set(v for f in caps for v in f.verts)
region=set(cv)
if REGION=='capnb':
    for v in list(cv):
        for e in v.link_edges: region.add(e.other_vert(v))
reg=sorted(v.index for v in region)
# adjacency within region
nb={i:[e.other_vert(bm.verts[i]).index for e in bm.verts[i].link_edges] for i in reg}
interior=[i for i in reg if all(j in region for j in nb[i])] if REGION=='capnb' else sorted(v.index for v in cv if all(f in cset for f in v.link_faces))
REP={'state':STATE,'tag':TAG,'cap_faces':len(caps),'region':len(reg),'interior':len(interior)}
def posed(clip,f):
    arm.animation_data.action=bpy.data.actions[clip]; scn.frame_set(f); bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get(); e=me.evaluated_get(dg); m=e.to_mesh()
    a=np.array([(e.matrix_world@v.co)[:] for v in m.vertices]); e.to_mesh_clear(); return a
rest=np.array([v.co[:] for v in me.data.vertices])
A=posed('aim',62)
# local torso transform rest->posed from flank neighbours (non-region verts adjacent to region), Kabsch
nbr=set()
for i in reg:
    for j in nb[i]:
        if j not in region: nbr.add(j)
nbr=sorted(nbr)
X=rest[nbr]-rest[nbr].mean(0); Y=A[nbr]-A[nbr].mean(0)
U,S_,Vt=np.linalg.svd(X.T@Y); Rm=Vt.T@U.T
if np.linalg.det(Rm)<0: Vt[-1]*=-1; Rm=Vt.T@U.T
tv=A[nbr].mean(0)-Rm@rest[nbr].mean(0)
# target: source surface carried by torso transform
tgt={}
for i in interior:
    loc,nrm,fi,d=bvh.find_nearest(Vector(rest[i]),0.06)
    if loc is not None: tgt[i]=Rm@np.array(loc[:])+tv
Pp=A.copy()
for it in range(IT):
    newp={}
    for i in interior:
        avg=Pp[nb[i]].mean(0) if nb[i] else Pp[i]
        p=Pp[i]+0.6*(avg-Pp[i])
        if i in tgt: p=p+SRCW*(tgt[i]-p)
        newp[i]=p
    for i,p in newp.items(): Pp[i]=p
Dw=Pp-A
mv=np.linalg.norm(Dw[interior],axis=1)
REP['posed_correction_mm']=[round(float(np.median(mv))*1000,1),round(float(mv.max())*1000,1)]
# inverse blended skin matrix per vertex (armature space ~ world; mesh object identity assumed)
bpy.context.view_layer.update()
bones={b.name:b for b in arm.data.bones}
def skin_mats():
    out={}
    for pb in arm.pose.bones:
        out[pb.name]=np.array(arm.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()@arm.matrix_world.inverted())
    return out
SM=skin_mats()
gname={g.index:g.name for g in me.vertex_groups}
Minv_world=np.array(me.matrix_world.inverted())
Drest={}
for i in interior:
    M=np.zeros((4,4))
    for g in me.data.vertices[i].groups:
        n=gname[g.group]
        if n in SM: M+=g.weight*SM[n]
    if abs(np.linalg.det(M[:3,:3]))<1e-9: continue
    d=np.linalg.inv(M)@np.r_[Dw[i],0.0]
    Drest[i]=d[:3]
if me.data.shape_keys is None: me.shape_key_add(name='Basis')
for kb in list(me.data.shape_keys.key_blocks):
    if kb.name=='luna_aim_flank_corr': me.shape_key_remove(kb)
kb=me.shape_key_add(name='luna_aim_flank_corr'); kb.slider_min=0; kb.slider_max=1
for i,d in Drest.items(): kb.data[i].co=Vector(rest[i]+d)
# animate: 1 on aim/fire, 0 on idle/walk/run
sk=me.data.shape_keys; sk.animation_data_create()
for c in ['idle','walk','run','aim','fire']:
    act=bpy.data.actions.new('corr_'+c); act.use_fake_user=True
    fc=act.fcurves.new('key_blocks["luna_aim_flank_corr"].value')
    a=bpy.data.actions[c]; f0,f1=int(a.frame_range[0]),int(a.frame_range[1])
    val=1.0 if c in ('aim','fire') else 0.0
    for f in (f0,f1): fc.keyframe_points.insert(f,val)
    tr=sk.animation_data.nla_tracks.new(); tr.name='corr_'+c; st=tr.strips.new('corr_'+c,f0,act)
kb.value=0
bm.free()
# verify posed result
A2=posed('aim',62)
chk=np.linalg.norm(A2[interior]-Pp[interior],axis=1)
REP['verify_posed_err_mm']=[round(float(np.median(chk))*1000,2),round(float(chk.max())*1000,2)]
arm.animation_data.action=None
for c in ['idle','walk','run','aim','fire']: bpy.data.actions[c].use_fake_user=True
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
json.dump(REP,open(ROOT+'/logs/r5c_%s.json'%TAG,'w'),indent=1); print('R5C',json.dumps(REP),flush=True)
